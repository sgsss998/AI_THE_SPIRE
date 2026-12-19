"""Replay second-city rewards with the poison-and-card return variant of the Bronze orb boundary."""
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from ..regrow import shapes_build
from ..orb_turn import candidate as orb_return
from . import and_ecto

make_engine=and_ecto.make_engine

def assembled_at(module):
    if module is shapes_build:return orb_return
    base=assembled_at(module.base)
    return SimpleNamespace(make_session=_local_dependencies(module.make_session,base=base))

assembled=assembled_at(and_ecto.parent)
def make_session(engine=None):return assembled.make_session(make_engine() if engine is None else engine)
