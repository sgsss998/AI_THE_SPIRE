from ...deep_state.regrow import shapes_build as base
from . import session

def make_engine():
    return session.install(base.make_engine())

def make_session(engine=None):
    e=make_engine() if engine is None else engine
    result=base.make_session(e)
    previous=result.project
    result.project=lambda f:session.project(previous(f),e)
    return result
