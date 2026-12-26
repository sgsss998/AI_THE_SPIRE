from ..shape_parties import candidate as parent
from . import session
def make_engine():return session.install(parent.make_engine())
def make_session(engine=None):
    e=make_engine() if engine is None else engine;s=parent.make_session(e);old=s.project
    s.project=lambda f:session.project(old(f),e)
    return s
