from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from . import chest_candidate as parent,gifts
class Setup(gifts.GiftMixin,parent.Setup):pass
class Engine(parent.Engine):setup_class=Setup
def make_engine():return _local_dependencies(parent.make_engine,Engine=Engine)()
def make_session(engine=None):
    engine=make_engine() if engine is None else engine
    s=parent.make_session(engine);pub=s._project
    s._project=lambda f:gifts.project(pub(f),engine)
    return s
