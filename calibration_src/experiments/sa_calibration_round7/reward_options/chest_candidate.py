from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from .. import elite_and_campfire as base
from . import candidate,legacy_chests
class Setup(legacy_chests.OlderTreasureMixin,base.Setup):pass
class Engine(base.Engine):setup_class=Setup
def make_engine():
    maker=_local_dependencies(base.build,Engine=Engine)
    return _local_dependencies(base.make_engine,build=maker)()
def make_session(engine=None):
    engine=make_engine() if engine is None else engine
    s=candidate.make_session(engine);old=s._project
    def publish(f):return legacy_chests.core.project(old(f),engine)
    s._project=publish;return s
