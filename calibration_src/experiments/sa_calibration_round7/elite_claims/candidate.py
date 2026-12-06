from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from .. import belt_and_hand as old
from ..reward_family import belt_candidate as base
from .session import EliteMixin,project

class Setup(EliteMixin,base.Setup):pass
class Engine(base.Engine):setup_class=Setup
make_engine=_local_dependencies(base.make_engine,Engine=Engine)
def make_session(engine=None):
    engine=make_engine() if engine is None else engine
    s=old.make_session(engine);publish=s._publish
    def advance(f):
        s._public=project(publish(f),engine)
        return s._public
    s._publish=advance;return s
