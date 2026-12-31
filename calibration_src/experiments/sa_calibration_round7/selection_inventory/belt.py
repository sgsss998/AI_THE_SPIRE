"""Use and discard physical potions while the original hand picker remains open."""
from dataclasses import replace
from functools import lru_cache
from numbers import Integral
from pathlib import Path
from tempfile import TemporaryDirectory

from experiments.hand_binding_v3.model_env import _model_frame
from experiments.public_action_memory_v1.memory import Action
from experiments.public_action_memory_v1.policy import _view
from silent_env.interface import InterfaceMismatch
from silent_env.policy_actions import POLICY_VERSION
from silent_env.runtime import StaleFrameError, UnverifiedSemanticsError
from ..death_family.thief_rewards.observation.build import build
from ..shop_range.audit import POT,REL
from .session import SETUP_GAPS
HERE=Path(__file__).resolve().parent
GAP='hand_belt_effect_or_target_unverified'
DRINKS={'EXPLOSIVE_POTION','DISTILLED_CHAOS'}
EFFECT_WIDTH=50
AUTOPLAY_SLOTS=10
ROW_WIDTH=10
WIDTH=EFFECT_WIDTH+AUTOPLAY_SLOTS*ROW_WIDTH
ZERO=(0,)*WIDTH

@lru_cache(maxsize=1)
def kernel():
    with TemporaryDirectory() as temp:return build(temp,HERE/'belt.cpp','_r7_hand_select_belt')


def menu(f,raw):
    if (raw is None or f.done or f.engine_steps!=raw.engine_steps or f.state.vector[5:8]!=(20,9,1)
        or f.page not in ('DELEGATED','SETUP_HAND') or raw.packet_sha256!=raw.choice_metadata['packet_sha256']
        or not raw.choice_metadata['selection']['combat_select_active'] or not any(f.supported_actions[110:120]+f.supported_actions[172:173]+f.supported_actions[179:189])):return None
    if f.page=='SETUP_HAND':
        if raw.choice_metadata['selection']['task_name']!='SETUP':return None
    elif not raw.hand_order.active:return None
    v=f.state.vector
    if not (0<int(v[16])<=5 and v[16:22]==raw.raw_base[16:22] and not any(v[17+int(v[16]):22])):return None
    belt={slot:POT.get(int(k)) for slot,k in enumerate(v[17:17+int(v[16])]) if k}
    if not belt or None in belt.values():return None
    toy=any(REL.get(int(k))=='TOY_ORNITHOPTER' for k in v[32:112:2] if k)
    drops={105+j for j in belt}
    use={70+j for j,k in belt.items() if k in DRINKS and not toy}
    complete=all(k=='FAIRY_POTION' or (k in DRINKS and not toy) for k in belt.values())
    return drops,use,complete


def install(engine):
    stack=engine._inner.delegate
    if engine._current is not None or vars(engine).get('_r7_hand_belt_installed'):raise InterfaceMismatch('Install before the first hand decision')
    engine._r7_hand_belt_installed=True
    engine._hand_potion_tags=False
    raw_source=engine._source
    old_capture,old_render,old_step=stack._capture,stack._render,stack.step
    mem=stack._memory
    memory_step=mem.step
    receipt=None

    def update_memory(before,eid,after):
        if receipt is None:return memory_step(before,eid,after)
        if receipt!=(before.frame_id,eid) or mem.source is not before or after.engine_steps!=before.engine_steps+1:
            raise InterfaceMismatch('Potion replay crossed the card-history boundary')
        if mem.memory is not None:
            a,_=_view(before,mem.backend,mem.run);b,_=_view(after,mem.backend,mem.run)
            if a!=replace(b,observation=a.observation):raise InterfaceMismatch('Potion changed physical cards in the open picker')
            mem.memory.accept(a,Action('observe'),b,evidence=after.packet_sha256)
        mem.source=after

    mem.step=update_memory
    def publish(f):
        spec=menu(f,raw_source._current)
        if spec is None:return f
        drops,uses,complete=spec;ids=drops|uses
        engine._hand_belt_card_controls=(raw_source._current.frame_id,f.page,f)
        if any(f.supported_actions[i] for i in ids):raise InterfaceMismatch('Another handler owns the selected hand belt')
        mask=tuple(on or i in ids for i,on in enumerate(f.supported_actions))
        known=f.policy_mask is not None or f.page=='SETUP_HAND' and set(f.action_gaps)<=SETUP_GAPS
        gaps=tuple(g for g in f.action_gaps if g not in SETUP_GAPS)
        if not complete:gaps+= (GAP,)
        stack._current=replace(f,supported_actions=mask,policy_mask=mask if complete and known else None,action_gaps=gaps)
        return stack._current

    def render():return publish(old_render())
    stack._render=render
    def capture(source):
        out=old_capture(source)
        return out if out.page=='SETUP_HAND' else publish(out)
    stack._capture=capture
    def request(action,*,frame_id,action_version):
        nonlocal receipt
        with stack._lock:
            f=stack._current;raw=raw_source._current
            spec=menu(f,raw) if f is not None else None
            if (spec is None or isinstance(action,bool) or not isinstance(action,Integral) or action not in spec[0]|spec[1]):
                return old_step(action,frame_id=frame_id,action_version=action_version)
            if frame_id!=f.frame_id or stack._source_id!=raw.frame_id or raw.engine_steps!=raw_source._env.steps:raise StaleFrameError('Expired hand potion decision')
            if action_version!=POLICY_VERSION or not f.supported_actions[action]:raise UnverifiedSemanticsError('Potion is not offered in this hand')
            stack._provider.peek()
            drink=action in spec[1];slot=action-(70 if drink else 105);wire=int(f.state.vector[17+slot])
            eid=50+5*slot if drink else 75+slot
            layout=stack._layout;moves=tuple(stack._moves)
            before=raw.raw_base
            kernel().apply(raw_source._env,raw.engine_steps,int(before[26]),slot,wire,drink)
            if drink:engine._hand_potion_tags=True
            post=raw_source._capture();expected=list(before);expected[17+slot]=0
            if post.raw_base!=tuple(expected):raise InterfaceMismatch('Potion changed another public field before hand confirmation')
            core=stack._delegate
            core._current=_model_frame(post);stack._transition=(raw,eid,None);receipt=(raw.frame_id,eid)
            try:out=stack._capture(core._current)
            finally:stack._transition=receipt=None
            if layout is not None:
                stack._layout=layout;stack._moves=list(moves);out=stack._render()
            return out
    stack.step=request
    return engine


def queue(frame,engine):
    if not frame.state.vector[7] or frame.done:return ZERO
    actual=engine._source._env
    effects=tuple(kernel().queue(actual)) if engine._hand_potion_tags else ZERO[:EFFECT_WIDTH]
    autoplay=kernel().autoplay(actual)
    if not autoplay:return effects+ZERO[EFFECT_WIDTH:] if any(effects) else ZERO
    remaining=list(ZERO[EFFECT_WIDTH:])
    for position,*card in autoplay:
        if not 0<=position<AUTOPLAY_SLOTS or len(card)!=ROW_WIDTH:raise InterfaceMismatch('Invalid physical autoplay row')
        start=position*ROW_WIDTH;remaining[start:start+ROW_WIDTH]=card
    return effects+tuple(remaining)

def attach(owner,engine):
    """Keep corpse settlement's physical-card checks separate from our independent potion authority."""
    from ..death_family import session as family
    node=owner
    while not isinstance(node,family.r3.TransitionSession):
        node=next((vars(node)[k] for k in ('delegate','base','owner','_owner') if k in vars(node)),None)
        if node is None:raise InterfaceMismatch('No physical combat settlement owner')
    pages=node.pages
    if pages._source is not None or getattr(pages,'_hand_belt_scope',False):raise InterfaceMismatch('Install before combat')
    old=pages._publish
    def publish(f):
        payload=vars(engine).get('_hand_belt_card_controls')
        raw=engine._raw
        if not payload or raw is None or payload[0]!=raw.frame_id or f.page!=payload[1] or f.engine_steps!=raw.engine_steps:
            return old(f)
        metadata=menu(f,raw);before=payload[2]
        if metadata is None or f is not pages._parent._current:return old(f)
        drops,uses,known=metadata;extras=drops|uses
        if not all(f.supported_actions[i] for i in extras):return old(f)
        stripped=tuple(bit and i not in extras for i,bit in enumerate(f.supported_actions))
        if stripped[:len(before.supported_actions)]!=before.supported_actions or any(stripped[len(before.supported_actions):]):return old(f)
        card_frame=replace(f,supported_actions=stripped,policy_mask=stripped if before.policy_mask is not None else None,
                           action_gaps=before.action_gaps)
        # The old settlement proves only the originally bound hand and corpse buttons.
        # It requires identity with its immediate parent and records this source for the next input.
        pages._parent._current=card_frame
        try:
            settled=old(card_frame)
        finally:
            pages._parent._current=f
            if pages._source is card_frame:pages._source=f
        if not any(settled.supported_actions):return settled
        mask=tuple(on or i in extras for i,on in enumerate(settled.supported_actions))
        gaps=tuple(g for g in settled.action_gaps if g not in SETUP_GAPS)
        if not known and GAP not in gaps:gaps+=(GAP,)
        complete=not gaps and (settled.policy_mask is not None or f.page=='SETUP_HAND' and set(settled.action_gaps)<=SETUP_GAPS)
        pages._current=replace(settled,supported_actions=mask,policy_mask=mask if complete else None,action_gaps=gaps)
        return pages._current
    pages._publish=publish;pages._hand_belt_scope=True
    return owner
