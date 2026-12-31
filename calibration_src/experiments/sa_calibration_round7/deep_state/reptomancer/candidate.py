from ..darkling_blast import candidate as parent
from .session import Session
make_engine=parent.make_engine
def make_session(engine=None):
    e=make_engine() if engine is None else engine
    return Session(parent.make_session(e),e)
