from ..city_victims import candidate as parent
from . import session
def make_engine():return session.install(parent.make_engine())
def make_session(engine=None):
    engine=make_engine() if engine is None else engine
    owner=parent.make_session(engine);previous=owner.project
    owner.project=lambda f:session.project(previous(f),engine)
    return owner
