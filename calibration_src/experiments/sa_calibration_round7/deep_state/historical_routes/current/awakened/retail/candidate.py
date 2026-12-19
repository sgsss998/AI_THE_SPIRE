from dataclasses import replace
from functools import lru_cache
from .. import candidate as base
from ..candidate import Projected,version
from . import rebirth
TAG='+awakened-rebirth-v1'
make_engine=base.make_engine
checks=base.checks
class Session(Projected):
    def project(self,f):return replace(f,state=replace(f.state,state_version=f.state.state_version+TAG))
def make_session(engine=None):
    e=make_engine() if engine is None else engine
    return Session(rebirth.attach(base.make_session(e)),e)
@lru_cache
def interface_signature():return version(base.interface_signature(),make_session,TAG,('deep_state/historical_routes/current/awakened/retail/rebirth.py','deep_state/historical_routes/current/awakened/retail/candidate.py'))
