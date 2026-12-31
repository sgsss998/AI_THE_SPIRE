"""Settle the actual Sear move history and orb advancement before sampling a lethal end-turn."""
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory
from silent_env.interface import InterfaceMismatch
from silent_env.observation import schema
from ...death_family.thief_rewards.observation.build import build

HEX=schema()['enums']['MonsterId']['HEXAGHOST']+1
@lru_cache
def kernel():
    with TemporaryDirectory() as t:
        return build(t,Path(__file__).with_name('terminal.cpp'),'_r7_hex_sear_terminal')

def install(engine):
    if engine._current is not None or getattr(engine,'_sear_terminal_installed',False):
        raise InterfaceMismatch('Install the terminal Sear handler once before reset')
    engine._sear_terminal_installed=True
    src=engine._source
    previous=engine.step
    capture=src._capture
    pending=None
    def capture_after_physical_step(*args,**kwargs):
        nonlocal pending
        if pending is not None and src._env.steps==pending[0]+1:
            _,receipt=pending;pending=None
            kernel().settle(src._env,receipt)
        return capture(*args,**kwargs)
    def step(a,*,frame_id,action_version):
        nonlocal pending
        with engine._lock:
            f=engine._current
            if (a==170 and f is not None and not f.done and f.supported_actions[170]
                    and f.frame_id==frame_id and f.action_version==action_version and f.state.vector[993]==HEX):
                receipt=kernel().begin(src._env,f.engine_steps)
                if receipt is not None:pending=(f.engine_steps,receipt)
            try:return previous(a,frame_id=frame_id,action_version=action_version)
            finally:pending=None
    src._capture=capture_after_physical_step
    engine.step=step
    return engine
