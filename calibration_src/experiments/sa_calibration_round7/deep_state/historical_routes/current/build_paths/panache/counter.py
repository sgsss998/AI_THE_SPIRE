"""Read the number of played cards remaining before the next Panache trigger."""
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory
from experiments.sa_calibration_round7.death_family.thief_rewards.observation.build import build
@lru_cache
def observer():
    with TemporaryDirectory() as tmp:
        return build(tmp,Path(__file__).with_name('count.cpp'),'_r7_panache_count')
def remaining(engine,frame):
    v=frame.state.vector
    if frame.done or v[5:8]!=(20,9,1) or not v[974]:
        return 0
    return observer().read(engine._source._env,frame.engine_steps)
