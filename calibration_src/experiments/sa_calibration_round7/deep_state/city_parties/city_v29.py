from ... import orb_cards as base
from ..bronze_boss.orb_death import attach as captured_orb
from .session import attach
make_engine=base.make_engine


def make_session(engine=None):
    engine=make_engine() if engine is None else engine
    return attach(captured_orb(base.make_session(engine)))
