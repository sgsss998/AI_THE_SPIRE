"""Keep the shown intent separate from a Sentry move that was already rolled."""
from dataclasses import replace
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory
from ..registered_guardian_terminal.session import build
from ..registered_round22_offer.session import SENTRY

@lru_cache
def kernel():
    with TemporaryDirectory() as folder:
        return build(folder, Path(__file__).with_name('settle.cpp'),'_r7_sentry_fatal_second_beam')


def install(engine):
    if getattr(engine,'_fatal_second_sentry_registered',False):
        return engine
    source=engine._source
    old_capture,old_step=source._capture,engine.step
    pending=None
    engine._sentry_terminal_intent=None
    def capture(*args,**kwargs):
        nonlocal pending
        if pending and source._env.steps==pending[0]+1:
            steps,proof,shown=pending
            pending=None
            if kernel().settle(source._env,proof):
                engine._sentry_terminal_intent=(source._env,steps+1,shown)
        return old_capture(*args,**kwargs)
    def step(action,*,frame_id,action_version):
        nonlocal pending
        with engine._lock:
            f=engine._current
            if action==170 and f and f.frame_id==frame_id and f.action_version==action_version and not f.done and f.supported_actions[170]:
                v=f.state.vector
                if (v[5:8]==(20,9,1) and v[993:1149:52]==(SENTRY,)*3 and not any(v[1149:1253])
                        and v[999] and v[1051] and not v[1103] and v[1000]==6 and v[1052]==1 and v[1054]==1
                        and v[0]>0 and v[0]+v[900]<=v[1053]):
                    proof=kernel().begin(source._env,f.engine_steps)
                    if proof is not None:
                        pending=(f.engine_steps,proof,v[1000:1003])
            try:
                return old_step(action,frame_id=frame_id,action_version=action_version)
            finally:
                pending=None
    engine.step,source._capture=step,capture
    engine._fatal_second_sentry_registered=True
    return engine


def project(frame,engine):
    retained=engine._sentry_terminal_intent
    if not retained or not frame.done or engine._source._env is not retained[0] or frame.engine_steps!=retained[1]:
        return frame
    v=frame.state.vector
    if v[0]>0 or v[993:1149:52]!=(SENTRY,)*3 or v[1000]!=1 or v[1052]!=1:
        return frame
    return replace(frame,state=replace(frame.state,vector=v[:1000]+retained[2]+v[1003:]))
