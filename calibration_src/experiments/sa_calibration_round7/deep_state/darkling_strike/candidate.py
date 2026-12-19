from ..reptomancer_seven import candidate as base
from . import session
def make_engine():return session.install(base.make_engine())
def make_session(engine=None):
    e=make_engine() if engine is None else engine
    s=base.make_session(e)
    owner=s.delegate.delegate.delegate
    previous=owner.project
    owner.project=lambda f:session.project(previous(f),e)
    return s
