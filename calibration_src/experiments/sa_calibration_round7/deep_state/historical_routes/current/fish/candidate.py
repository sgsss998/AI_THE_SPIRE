from dataclasses import replace
from functools import lru_cache
from .....bonfire_offerings import Session as Projected
from .....opening_inventory import version
from ....hand_casualties import candidate as base
from . import session
TAG='+boss-fish-spent-lament-v1'
def make_engine(*,neow_curse_timing='settled'):return session.install(base.make_engine(neow_curse_timing=neow_curse_timing))
class Session(Projected):
    def project(self,f):
        f=session.project(f,self.engine)
        return replace(f,state=replace(f.state,state_version=f.state.state_version+TAG))
def make_session(engine=None):
    e=make_engine() if engine is None else engine
    return Session(base.make_session(e),e)
@lru_cache
def interface_signature():return version(base.interface_signature(),make_session,TAG,('deep_state/historical_routes/current/fish/session.py','deep_state/historical_routes/current/fish/candidate.py'))
checks=base.checks
