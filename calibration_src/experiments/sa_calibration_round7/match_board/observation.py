"""Read the 12 physical board faces including unflipped cards, without advancing the game."""
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory

from experiments.match_play193.board import EVENT
from ..death_family.thief_rewards.observation.build import build

HERE = Path(__file__).resolve().parent


@lru_cache(maxsize=1)
def observer():
    with TemporaryDirectory() as folder:
        return build(folder, HERE/"faces.cpp", "_r7_match_faces")


def faces(engine, frame):
    source = engine._source
    raw = source._current
    if raw is None or source._env.steps != frame.engine_steps or raw.engine_steps != frame.engine_steps:
        raise ValueError("The active decision has changed")
    if raw.raw_base[6:10] != (1,0,3,EVENT):
        return (0,)*24
    return tuple(observer().read(source._env, frame.engine_steps))
