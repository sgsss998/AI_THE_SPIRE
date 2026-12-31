from ..darkling_strike import candidate as base
from .session import attach
make_engine=base.make_engine
def make_session(engine=None):
    return attach(base.make_session(make_engine() if engine is None else engine))
