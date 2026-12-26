"""Preserve original reward modifiers, physical card identities and pending boss discards."""
from dataclasses import replace
from functools import lru_cache
from . import verified_city_and_matches as previous
from .bonfire_offerings import Session as Projected
from .opening_inventory import version
from .development_pairs.elite_modifiers import candidate as modifiers
from .development_pairs.bottled_removal import candidate as removal
from .development_pairs.bonfire_spirits import candidate as bonfire
from .deep_state.historical_routes.current.build_paths.fairy import hand, paused_hand

parent = bonfire.wrap(removal.wrap(modifiers.wrap(previous)))
make_engine = parent.make_engine
checks = parent.checks
TAG = '+physical-rewards-and-boss-discard-v1'
SOURCES = ('verified_modifiers_and_card_identity.py',
           'deep_state/historical_routes/current/build_paths/fairy/hand.py',
           'deep_state/historical_routes/current/build_paths/fairy/paused_hand.py')

class Public(Projected):
    def project(self, frame):
        return replace(frame, state=replace(frame.state, state_version=frame.state.state_version + TAG))

def make_session(engine=None):
    engine = make_engine() if engine is None else engine
    return Public(paused_hand.attach(hand.attach(parent.make_session(engine))), engine)

@lru_cache
def interface_signature():
    return version(parent.interface_signature(), make_session, TAG, SOURCES)
