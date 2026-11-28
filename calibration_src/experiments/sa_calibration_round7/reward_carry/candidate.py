from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from .. import boxes_and_discovery as old
from .session import CarryMixin,project
class Setup(CarryMixin,old.Setup):pass
class Engine(old.Engine):setup_class=Setup
def make_engine():
    return old.parent.legacy.install(_local_dependencies(old.parent.belt.make_engine,Engine=Engine)())
def make_session(engine=None):
    engine=make_engine() if engine is None else engine
    s=old.make_session(engine);orig=s._publish
    def render(f):
        s._public=project(orig(f),engine);return s._public
    s._publish=render;return s
