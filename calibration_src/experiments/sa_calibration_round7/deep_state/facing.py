"""Read the player's facing when both fourth-act elites can still back-attack."""
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory

from silent_env.interface import InterfaceMismatch
from silent_env.observation import schema
from silent_env.runtime import StaleFrameError
from ..death_family.thief_rewards.observation.build import build

HERE=Path(__file__).resolve().parent
MONSTERS=schema()['enums']['MonsterId']
SHIELD,SPEAR=MONSTERS['SPIRE_SHIELD']+1,MONSTERS['SPIRE_SPEAR']+1


@lru_cache(maxsize=1)
def observer():
    with TemporaryDirectory() as temporary:
        return build(temporary,HERE/'facing.cpp','_r7_spire_facing')


def facing(engine,frame):
    """0 outside an active pincer, 1 facing the shield on the left, 2 facing the spear on the right."""
    v=frame.state.vector
    if frame.done or not v[7] or v[4]!=4 or (v[993],v[1045])!=(SHIELD,SPEAR):
        return 0
    s=engine._source
    if s._env.steps!=frame.engine_steps or s._current is None or s._current.engine_steps!=frame.engine_steps:
        raise StaleFrameError('Different underlying fourth-act battle')
    raw=s._current.raw_base
    if (raw[993],raw[1045])!=(v[993],v[1045]):
        raise InterfaceMismatch('The two monster slots no longer identify Shield and Spear')
    return int(observer().read(s._env,frame.engine_steps))
