from .. import fixed as base
from . import session
def make_engine():return session.install(base.make_engine())
def make_session(engine=None):
    e=make_engine() if engine is None else engine
    s=base.make_session(e);previous=s.project;s.project=lambda f:session.project(previous(f),e)
    return s
