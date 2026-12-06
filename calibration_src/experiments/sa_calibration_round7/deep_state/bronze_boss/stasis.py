"""Read the two Bronze Orbs' actual prisoners, before allocating a schema extension."""
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory
from ...death_family.thief_rewards.observation.build import build
from ...death_family.session import MONSTERS
from silent_env.runtime import StaleFrameError


@lru_cache(maxsize=1)
def observer():
    with TemporaryDirectory() as tmp:
        return build(tmp,Path(__file__).with_suffix('.cpp'),'_r7_bronze_stasis')


def captured(engine,frame):
    v=frame.state.vector
    if frame.done or v[4:9]!=(2,20,9,1,7) or v[1045]!=MONSTERS['BRONZE_AUTOMATON']+1:
        return (0,)*16
    if engine._source._current.engine_steps!=frame.engine_steps:
        raise StaleFrameError('Different bronze battle')
    return tuple(observer().read(engine._source._env,frame.engine_steps))
