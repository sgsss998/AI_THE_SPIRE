"""Original physical-hand transition rules with explicit target and slot decoding."""
from dataclasses import replace
from numbers import Integral
from experiments.hand_binding_v3.model_env import _model_frame
from experiments.public_action_memory_v1.memory import Action
from experiments.public_action_memory_v1.policy import _view
from silent_env.interface import InterfaceMismatch
from silent_env.policy_actions import POLICY_VERSION
from silent_env.runtime import StaleFrameError,UnverifiedSemanticsError
from ..belt import GAP,SETUP_GAPS


def install_physical_hand_belt(engine,menu,kernel):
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
            drink=action in spec[1]
            target=None
            if 75<=action<105:
                target,slot=divmod(action-75,5)
            else:
                slot=action-(70 if drink else 105)
            wire=int(f.state.vector[17+slot])
            eid=50+5*slot+(target or 0) if drink else 75+slot
            layout=stack._layout;moves=tuple(stack._moves)
            before=raw.raw_base
            kernel.apply(raw_source._env,raw.engine_steps,int(before[26]),slot,wire,drink,target)
            if drink:engine._hand_potion_tags=True
            post=raw_source._capture();expected=kernel.expected(before,slot,wire,drink)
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
