from ...cursed_tome import candidate as tome
from .expanded import attach
make_engine=tome.make_engine


def make_session(engine=None):
    engine=make_engine() if engine is None else engine
    return tome.Session(attach(tome.orbs(tome.v28.make_session(engine))),engine)
