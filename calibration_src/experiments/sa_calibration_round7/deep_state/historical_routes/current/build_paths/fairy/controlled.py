"""Apply the exact same Fairy bridge on the test runner which supports directed encounter resets."""
from dataclasses import replace
from functools import lru_cache
from ...awakened.retail import candidate as base
from ...awakened.candidate import Projected,version
from . import session
TAG='+r7-awakened-fairy-controlled-v1'
make_engine=base.make_engine
checks=base.checks
class Session(Projected):
    def project(self,f):return replace(f,state=replace(f.state,state_version=f.state.state_version+TAG))
def make_session(engine=None):
    e=make_engine() if engine is None else engine
    return Session(session.attach(base.make_session(e)),e)
@lru_cache
def interface_signature():return version(base.interface_signature(),make_session,TAG,('deep_state/historical_routes/current/build_paths/fairy/session.py','deep_state/historical_routes/current/build_paths/fairy/controlled.py'))
