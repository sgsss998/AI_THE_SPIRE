from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from . import candidate as base,lightning
class Setup(lightning.BottleMixin,base.base.Setup):pass
class Engine(base.Engine):setup_class=Setup
def make_engine():return lightning.install(_local_dependencies(base.make_engine,Engine=Engine)())
def make_session(engine=None):
    engine=make_engine() if engine is None else engine
    s=base.make_session(engine);prev=s._publish
    def update(f):
        s._public=lightning.project(prev(f),engine)
        return s._public
    s._publish=update;return s
