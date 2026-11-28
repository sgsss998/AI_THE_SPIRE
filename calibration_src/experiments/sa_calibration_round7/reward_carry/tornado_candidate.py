from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from . import candidate as base,tornado
class Setup(tornado.TornadoMixin,base.Setup):pass
class Engine(base.Engine):setup_class=Setup
def make_engine():
    e=base.old.parent.legacy.install(_local_dependencies(base.old.parent.belt.make_engine,Engine=Engine)())
    return tornado.install(e)
def make_session(engine=None):
    engine=make_engine() if engine is None else engine
    s=base.make_session(engine);publish=s._publish
    def render(f):
        s._public=tornado.project(publish(f),engine);return s._public
    s._publish=render;return s
