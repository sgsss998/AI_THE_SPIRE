"""Keep room interludes and seven physical card targets on the same interface as the later combat rules."""
from functools import lru_cache
from . import verified_boss_and_rewards as previous
from .development_pairs.following_combat import candidate as following
from .development_pairs.native_events import session
from .opening_inventory import version

parent = following.wrap(previous)
make_engine = parent.make_engine
checks = parent.checks


def make_session(engine=None):
    engine = make_engine() if engine is None else engine
    return session.Session(parent.make_session(engine),engine)


@lru_cache
def interface_signature():
    return version(parent.interface_signature(),make_session,session.TAG,
                   ('verified_room_decisions.py','development_pairs/native_events/session.py'))
