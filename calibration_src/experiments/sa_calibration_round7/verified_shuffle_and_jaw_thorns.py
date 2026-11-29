"""Combine the witnessed discard shuffle with physical thorns interruption in the three-Jaw-Worm battle."""
from dataclasses import replace
from functools import lru_cache
from .development_pairs.discard_shuffle_witness.edition import core as previous
from .deep_state.historical_routes.current.build_paths.jaws import session as jaw
from .bonfire_offerings import Session as Projected
from .opening_inventory import version
make_engine=previous.make_engine
checks=previous.checks
TAG='+observed-thorns-interrupt-jaw-v1'
SOURCES=('verified_shuffle_and_jaw_thorns.py','deep_state/historical_routes/current/build_paths/jaws/session.py')
class Public(Projected):
    def project(self,frame):
        return replace(frame,state=replace(frame.state,state_version=frame.state.state_version+TAG))
def make_session(engine=None):
    engine=make_engine() if engine is None else engine
    return Public(jaw.attach(previous.make_session(engine)),engine)
@lru_cache
def interface_signature():
    return version(previous.interface_signature(),make_session,TAG,SOURCES)
