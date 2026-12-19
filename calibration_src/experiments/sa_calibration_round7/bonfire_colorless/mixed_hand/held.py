"""One retained queue entry per regeneration or gambler potion drunk during a pending discard."""
from dataclasses import replace
from functools import lru_cache
from numbers import Integral
from pathlib import Path
from tempfile import TemporaryDirectory
from experiments.policy_neow_cards.session import require
from experiments.public_action_memory_v1.memory import Action
from experiments.public_action_memory_v1.policy import _view
from silent_env.runtime import StaleFrameError,UnverifiedSemanticsError
from ...selection_inventory import belt
from ...shop_range.audit import POT,REL
from ...combat_edges.last_stops.choices.session import cards
POTIONS={'GAMBLERS_BREW','REGEN_POTION'}
@lru_cache
def kernel():
    with TemporaryDirectory() as t:return belt.build(t,Path(__file__).with_name('held.cpp'),'_r7_discard_held')
def offers(e,f):
    if f is None or f.done or f.page!='DELEGATED' or f.state.vector[5:8]!=(20,9,1) or not any(f.state.vector[17:22]):return None
    raw=e._raw;v=f.state.vector
    if (raw is None or raw is not e._source._current or e._source._env.steps!=f.engine_steps or raw.engine_steps!=f.engine_steps or
        v[16:22]!=raw.raw_base[16:22] or raw.packet_sha256!=raw.choice_metadata['packet_sha256'] or not raw.hand_order.active):return None
    state=raw.choice_metadata['selection']
    if (not state['multi_task'] or state['task_name']!='DISCARD' or state['input_state']!=2 or
        len(raw.choice_metadata['choices'])<=state['pick_count'] or not state['pick_count'] or
        any(REL.get(x)=='TOY_ORNITHOPTER' for x in v[32:112:2] if x)):return None
    given={j:POT.get(x) for j,x in enumerate(v[17:22]) if x}
    slots={j for j,name in given.items() if name in POTIONS and f.supported_actions[105+j]}
    if not slots:return None
    full=all(j in slots or name=='FAIRY_POTION' or f.supported_actions[70+j] or any(f.supported_actions[75+5*t+j] for t in range(5)) for j,name in given.items())
    return slots,full

def project(f,e):
    spec=offers(e,f)
    if spec:
        slots,complete=spec
        mask=tuple(on or i-70 in slots for i,on in enumerate(f.supported_actions))
        gaps=tuple(g for g in f.action_gaps if not (g==belt.GAP and complete))
        f=replace(f,supported_actions=mask,policy_mask=mask if complete and not gaps else None,action_gaps=gaps)
    if not getattr(e,'_discard_held_tags',False) or not f.state.vector[7] or f.done:return f
    span=kernel().queue(e._source._env)
    if not any(span):return f
    v=list(f.state.vector)
    if len(v)<3223:raise ValueError('Signed hand queue fields required')
    for j,code in enumerate(span):
        if code:
            require(not v[3173+j],'Two effects claim the same action-queue position')
            v[3173+j]=code
    return replace(f,state=replace(f.state,vector=tuple(v)))

class Public:
    """Carry an authorized drink through a parent that already binds this physical bottle slot."""
    def remember(self,f):
        self._held_public=f
        return f
    def step(self,a,*,frame_id,action_version,**kwargs):
        with self._lock:
            f=self._held_public;e=self.engine;spec=offers(e,f)
            if not spec or isinstance(a,bool) or not isinstance(a,Integral) or a-70 not in spec[0]:
                return super().step(a,frame_id=frame_id,action_version=action_version,**kwargs)
            if frame_id!=f.frame_id:raise StaleFrameError('Expired public discard')
            if action_version!=f.action_version or not f.supported_actions[a]:raise UnverifiedSemanticsError('Unbound discard potion')
            e._discard_drink_proxy=(e._raw,105+a-70)
            try:return super().step(105+a-70,frame_id=frame_id,action_version=action_version,**kwargs)
            finally:e._discard_drink_proxy=None

def install(e):
    prior=e.step
    def advance(a,*,frame_id,action_version):
        f=e._current;origin=getattr(e,'_discard_drink_proxy',None)
        if origin is None or (e._raw,a)!=origin:
            return prior(a,frame_id=frame_id,action_version=action_version)
        with e._lock:
            if frame_id!=f.frame_id:raise StaleFrameError('Expired discard selector')
            if f.action_version!=action_version or not f.supported_actions[a]:raise UnverifiedSemanticsError('Unbound discard potion')
            env=e._source._env;r=e._raw;slot=a-105;before=cards(e);wire=int(f.state.vector[17+slot])
            mem=e._inner.delegate._memory;old_step=mem.step
            def observe(source,eid,after):
                require(source is r and mem.source is source and after.engine_steps==source.engine_steps+1,'Changed discard-history source')
                if mem.memory is not None:
                    start,_=_view(source,mem.backend,mem.run);end,_=_view(after,mem.backend,mem.run)
                    require(start==replace(end,observation=start.observation),'Potion changed card history before confirmation')
                    mem.memory.accept(start,Action('observe'),end,evidence=after.packet_sha256)
                mem.source=after
            kernel().drink(env,r.engine_steps,slot,wire)
            e._discard_held_tags=True
            mem.step=observe
            try:raw,after=e._refresh(r,50+slot*5)
            finally:mem.step=old_step
            want=list(r.raw_base);want[17+slot]=0
            require(raw.raw_base==tuple(want) and raw.hand_order==r.hand_order and cards(e)==before,'Potion disturbed an open physical discard')
            return after
    e.step=advance
    return e
