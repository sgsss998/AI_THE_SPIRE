"""Apply the exact same Fairy bridge on the test runner which supports directed encounter resets."""
from dataclasses import replace
from functools import lru_cache
from .. import controlled as base
from ....awakened.candidate import Projected,version
from .. import hand,paused_hand
TAG='+r7-awakened-paused-discard-controlled-v1'
make_engine=base.make_engine
checks=base.checks
class Session(Projected):
    def project(self,f):return replace(f,state=replace(f.state,state_version=f.state.state_version+TAG))
def make_session(engine=None):
    e=make_engine() if engine is None else engine
    return Session(paused_hand.attach(hand.attach(base.make_session(e))),e)
@lru_cache
def interface_signature():return version(base.interface_signature(),make_session,TAG,('deep_state/historical_routes/current/build_paths/fairy/paused_hand.py','deep_state/historical_routes/current/build_paths/fairy/hand.py','deep_state/historical_routes/current/build_paths/fairy/picker/controlled.py'))
