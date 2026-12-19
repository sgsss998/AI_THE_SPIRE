from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from .. import hidden_enemy_moves as v35
from . import session
v34=v35.parent
class Setup(session.LaterMixin,v34.Setup):pass
class Engine(v34.Engine):setup_class=Setup
build=_local_dependencies(v34.parent.city_claims.make_engine,build=_local_dependencies(v34.parent.city_claims.build,Engine=Engine))
make_engine=_local_dependencies(v34.parent.make_engine,build=build)
def make_session(engine=None):
    e=make_engine() if engine is None else engine;s=v35.make_session(e);old=s.project;s.project=lambda f:session.project(old(f),e)
    return s
