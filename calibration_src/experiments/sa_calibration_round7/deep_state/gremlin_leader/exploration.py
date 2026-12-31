"""Compose the released boss treasure/transform rules with the signed-order target experiment."""
from ...boss_victory import transform as base
from .session import Session
make_engine=base.make_engine
def make_session(engine=None):
    engine=make_engine() if engine is None else engine
    return Session(base.make_session(engine),engine)
