"""Expose the original event exit and boss-card gold while retaining the signed action coordinates."""
from functools import lru_cache
from dataclasses import replace
from . import settled_parties_and_shops
from .deep_events.wheel_relics import candidate as wheel
from .deep_state.historical_routes.current.fish import session as fish
from .bonfire_offerings import Session as Projected
from .opening_inventory import version

parent=wheel.wrap(settled_parties_and_shops)
TAG='+r7-wheel-exit-and-ceramic-boss-cards-v68'
checks=parent.checks

def make_engine(*,neow_curse_timing='settled'):
    return fish.install(parent.make_engine(neow_curse_timing=neow_curse_timing))

class Session(Projected):
    def project(self,f):
        f=fish.project(f,self.engine)
        return replace(f,state=replace(f.state,state_version=f.state.state_version+TAG))

def make_session(engine=None):
    e=make_engine() if engine is None else engine
    return Session(parent.make_session(e),e)

@lru_cache
def interface_signature():
    return version(parent.interface_signature(),make_session,TAG,('verified_wheel_and_fish.py','deep_state/historical_routes/current/fish/session.py'))
