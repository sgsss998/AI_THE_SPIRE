from . import survey,session,chests
from ..deep import session as deep
def make_engine():return chests.install(session.install(deep.install(survey.make_engine())))
def make_session(engine=None):
    e=make_engine() if engine is None else engine
    s=survey.make_session(e);old=s.project
    s.project=lambda f:session.project(deep.project(old(f),e),e)
    return s
