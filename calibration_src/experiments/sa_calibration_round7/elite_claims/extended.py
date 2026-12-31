from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from . import bottle_candidate as lower,lightning,pickups
class Setup(pickups.ExtraMixin,lower.Setup):pass
class Engine(lower.Engine):setup_class=Setup
def make_engine():
    return lightning.install(_local_dependencies(lower.base.make_engine,Engine=Engine)())
def make_session(engine=None):return lower.make_session(engine if engine is not None else make_engine())
