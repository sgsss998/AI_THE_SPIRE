from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from ..elite_claims import extended as base,lightning
from .emerald import EmeraldMixin
class Setup(EmeraldMixin,base.Setup):pass
class Engine(base.Engine):setup_class=Setup
def make_engine():return lightning.install(_local_dependencies(base.lower.base.make_engine,Engine=Engine)())
def make_session(engine=None):return base.make_session(engine if engine is not None else make_engine())
