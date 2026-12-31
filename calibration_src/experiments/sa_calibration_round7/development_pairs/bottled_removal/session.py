from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory
from ...death_family.thief_rewards.observation.build import build
from ...late_shops.remaining_goods.session import BOTTLE

HERE=Path(__file__).resolve().parent

@lru_cache(maxsize=1)
def observer():
    with TemporaryDirectory() as folder:return build(folder,HERE/'removal.cpp','_r7_bottled_permanent_removal')

def install(engine):
    if getattr(engine,'_bottled_permanent_removal',False):return engine
    old_step=engine.step
    def step(action,*,frame_id,action_version):
        with engine._lock:
            f=engine._current
            if not f or f.done or f.state.vector[6] not in (1,4) or f.state.vector[7] or not any(r in BOTTLE for r in f.state.vector[32:112:2]):
                return old_step(action,frame_id=frame_id,action_version=action_version)
            src=engine._source;env=src._env
            native=observer();before=native.prepare(env)
            if before is None:return old_step(action,frame_id=frame_id,action_version=action_version)
            old_capture=src._capture
            def capture():
                if env is src._env:native.settle(env,before)
                return old_capture()
            src._capture=capture
            try:return old_step(action,frame_id=frame_id,action_version=action_version)
            finally:src._capture=old_capture
    engine.step=step;engine._bottled_permanent_removal=True
    return engine
