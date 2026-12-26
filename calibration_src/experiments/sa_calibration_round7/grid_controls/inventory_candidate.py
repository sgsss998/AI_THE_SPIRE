from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from .. import boxes_and_discovery as parent
from .inventory import InventoryGridMixin


class Engine(InventoryGridMixin,parent.Engine):
    pass


build=_local_dependencies(parent.parent.belt.make_engine,Engine=Engine)


def make_engine(*,neow_curse_timing="settled"):
    return parent.parent.legacy.install(build(neow_curse_timing=neow_curse_timing))


def make_session(engine=None):
    return parent.make_session(make_engine() if engine is None else engine)
