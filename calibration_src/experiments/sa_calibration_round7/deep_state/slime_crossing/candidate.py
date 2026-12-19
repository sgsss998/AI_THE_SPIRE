from ..slime_split_bomb import candidate as parent
from .session import attach
make_engine=parent.make_engine
def make_session(engine=None):
    e=make_engine() if engine is None else engine
    return attach(parent.make_session(e),e)
