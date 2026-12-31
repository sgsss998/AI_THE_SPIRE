from ..discovery_card import candidate as base
from .session import attach
make_engine = base.make_engine


def make_session(engine=None):
    engine = make_engine() if engine is None else engine
    return attach(base.make_session(engine), engine)
