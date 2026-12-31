"""Read the four named relic flags at the same decision as the public inventory."""
from dataclasses import replace
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory
from experiments.common_relic193.rules import relic_id
from ..death_family.thief_rewards.observation.build import build

HERE = Path(__file__).resolve().parent
RELICS = tuple(relic_id(name) for name in ("LIZARD_TAIL", "MAW_BANK", "NECRONOMICON", "HOVERING_KITE"))


@lru_cache(maxsize=1)
def reader():
    with TemporaryDirectory() as folder:
        return build(folder, HERE/"flags.cpp", "_r7_relic_switches")


def project(frame, engine):
    values = frame.state.vector
    held = set(values[32:112:2])
    present = tuple(int(relic in held) for relic in RELICS)
    if not any(present):
        return frame
    core = engine._source._env
    if core.steps != frame.engine_steps or values[3] != core.floor:
        return frame
    fields = reader().read(core, frame.engine_steps)
    if tuple(fields[:4]) != present or fields[-1] != values[7]:
        return frame
    flags = (2, *fields[4:8])
    if values[2770:2775] == flags:
        return frame
    return replace(frame, state=replace(frame.state, vector=values[:2770]+flags+values[2775:]))
