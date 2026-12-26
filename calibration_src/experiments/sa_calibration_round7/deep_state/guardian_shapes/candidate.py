from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from ..darkling_loot import candidate as previous
from ..shape_parties import candidate as shapes
from .session import attach
make_engine=previous.make_engine
def replace_shapes(module):
    if module is shapes:return SimpleNamespace(make_session=_local_dependencies(module.make_session,attach=attach))
    return SimpleNamespace(make_session=_local_dependencies(module.make_session,parent=replace_shapes(module.parent)))
assembled=replace_shapes(previous)
def make_session(engine=None):return assembled.make_session(make_engine() if engine is None else engine)
