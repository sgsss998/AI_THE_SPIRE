from dataclasses import replace
from functools import lru_cache
from . import acrobatics as base
from .discard import guarded_picker
from ....bonfire_offerings import Session as Projected
from ....opening_inventory import version
TAG='+dagger-discard-potion-v1'
make_engine=base.make_engine
checks=base.checks
class Session(Projected):
    def project(self,f):return replace(f,state=replace(f.state,state_version=f.state.state_version+TAG))
def make_session(engine=None):
    e=make_engine() if engine is None else engine
    return Session(guarded_picker.attach(base.make_session(e)),e)
@lru_cache
def interface_signature():return version(base.interface_signature(),make_session,TAG,('deep_state/historical_routes/current/discard/guarded_picker.py','deep_state/historical_routes/current/guarded.py'))
