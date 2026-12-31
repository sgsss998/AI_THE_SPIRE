from .. import city_and_shrines as current
from ..ordinary_followup import discards
from . import descendants

make_engine=current.make_engine

def make_session(engine=None):
    engine=make_engine() if engine is None else engine
    target=current.assemble_targets(engine)
    physical=descendants.attach(discards.attach(target),engine)
    return current.Session(current.previous.Session(physical,engine),engine)
