from . import candidate as base
from .shapes import attach
make_engine=base.make_engine
def make_session(engine=None):
    engine=make_engine() if engine is None else engine
    return attach(base.make_session(engine))
