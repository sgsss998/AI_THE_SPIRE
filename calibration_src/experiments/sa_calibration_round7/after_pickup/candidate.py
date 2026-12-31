from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from .. import city_claims as parent
from .session import PickupMixin,project
class Setup(PickupMixin,parent.Setup):pass
class Engine(parent.Engine):setup_class=Setup
def make_engine():return _local_dependencies(parent.make_engine,build=_local_dependencies(parent.build,Engine=Engine))()
def make_session(engine=None):
    e=make_engine() if engine is None else engine
    s=parent.make_session(e);old=s._project
    s._project=lambda f:project(old(f),e)
    return s
