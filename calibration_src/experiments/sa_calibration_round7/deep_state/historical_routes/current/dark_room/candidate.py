from dataclasses import replace
from functools import lru_cache
from ..discard import candidate as base
from .....bonfire_offerings import Session as Projected
from .....opening_inventory import version
from . import session
TAG='+ordinary-darkling-clear-v1'
def make_engine(*,neow_curse_timing='settled'):return session.install(base.make_engine(neow_curse_timing=neow_curse_timing))
checks=base.checks
class Session(Projected):
    def project(self,f):
        f=session.project(f,self.engine)
        return replace(f,state=replace(f.state,state_version=f.state.state_version+TAG))
def make_session(engine=None):
    e=make_engine() if engine is None else engine
    return Session(base.make_session(e),e)
@lru_cache
def interface_signature():return version(base.interface_signature(),make_session,TAG,('deep_state/historical_routes/current/dark_room/session.py','deep_state/historical_routes/current/dark_room/candidate.py'))
