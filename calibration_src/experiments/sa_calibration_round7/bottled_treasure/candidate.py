from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from .. import city_and_shrines as parent
from . import session
class Setup(session.BottleMixin,parent.Setup):pass
class Engine(parent.Engine):setup_class=Setup
build=_local_dependencies(parent.targets.parent.city_claims.make_engine,build=_local_dependencies(parent.targets.parent.city_claims.build,Engine=Engine))
def make_engine():return session.install(_local_dependencies(parent.targets.parent.make_engine,build=build)())
def make_session(engine=None):
    e=make_engine() if engine is None else engine;s=parent.make_session(e);old=s.project;s.project=lambda f:session.project(old(f),e)
    return s
