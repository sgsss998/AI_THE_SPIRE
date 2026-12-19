from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from .. import books_and_gifts as base
from . import neow,rewards
class Setup(rewards.RewardsMixin,base.Setup):pass
class Engine(base.Engine):setup_class=Setup
build=_local_dependencies(base.city_claims.make_engine,build=_local_dependencies(base.city_claims.build,Engine=Engine))
def make_engine():return _local_dependencies(base.make_engine,build=build)()
def make_session(engine=None):
    e=make_engine() if engine is None else engine
    s=base.make_session(e);old=s.project;s.project=lambda f:neow.project(rewards.project(old(f),e),e)
    return s
