"""Keep entity-specific combat decisions and noncombat rewards in a signed physical interface."""
from dataclasses import replace
from functools import lru_cache

from . import physical_branches as parent
from .bonfire_offerings import Session as Projection
from .deep_events.v70_encounters import candidate as events
from .deep_state.historical_routes.current.awakened import session as awakened
from .deep_state.historical_routes.current.discard import acrobatics, guarded_picker
from .development_pairs.retail_combat import attack_grid, retained_split
from .opening_inventory import version

TAG = '+r7-physical-retain-and-event-results-v72'
noncombat = events.wrap(parent)
make_engine = noncombat.make_engine
checks = noncombat.checks


class Session(Projection):
    def project(self, frame):
        return replace(frame, state=replace(frame.state, state_version=frame.state.state_version + TAG))


def make_session(engine=None):
    engine = make_engine() if engine is None else engine
    session = noncombat.make_session(engine)
    session = awakened.attach(acrobatics.attach(guarded_picker.attach(session)))
    session = attack_grid.attach(retained_split.attach(session))
    return Session(session, engine)


@lru_cache
def interface_signature():
    sources = ('verified_event_and_retain.py', 'development_pairs/retail_combat/retained_split.py',
               'development_pairs/retail_combat/attack_grid.py', 'deep_state/historical_routes/current/awakened/session.py',
               'deep_state/historical_routes/current/discard/acrobatics.py',
               'deep_state/historical_routes/current/discard/guarded_picker.py')
    return version(noncombat.interface_signature(), make_session, TAG, sources)
