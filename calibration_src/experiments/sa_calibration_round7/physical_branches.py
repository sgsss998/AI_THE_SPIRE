"""Combine independent card choices, boss rewards and combat settlement receipts before adding process state."""
from dataclasses import replace
from functools import lru_cache
from . import physical_cards_and_bronze as previous
from .deep_events.distilled import candidate as discovery
from .deep_events.louse_offer import candidate as potion
from .deep_state.historical_routes.current.bell import session as bell
from .deep_state.historical_routes.current.shape_offers import session as shapes
from .deep_state.historical_routes.current.discard import session as discard
from .deep_state.historical_routes.current.dark_room import session as darklings
from .ordinary_pairs import child_split, fungal_effects
from .bonfire_offerings import Session as Projection
from .opening_inventory import version

parent=potion.wrap(discovery.wrap(previous))
checks=parent.checks
TAG='+r7-physical-branch-receipts-v71'

def make_engine(*,neow_curse_timing='settled'):
    engine=parent.make_engine(neow_curse_timing=neow_curse_timing)
    return darklings.install(bell.install(engine))

class Session(Projection):
    def project(self,frame):
        result=darklings.project(bell.project(frame,self.engine),self.engine)
        return replace(result,state=replace(result.state,state_version=result.state.state_version+TAG))

def make_session(engine=None):
    e=make_engine() if engine is None else engine
    public=discard.attach(shapes.attach(parent.make_session(e)))
    return Session(fungal_effects.attach(child_split.attach(public,e)),e)

@lru_cache
def interface_signature():
    files=('physical_branches.py','ordinary_pairs/child_split.py','ordinary_pairs/fungal_effects.py',
           'ordinary_pairs/horn_shuffle.py','deep_events/distilled/physical.cpp',
           'deep_state/historical_routes/current/bell/session.py','deep_state/historical_routes/current/shape_offers/session.py',
           'deep_state/historical_routes/current/discard/session.py','deep_state/historical_routes/current/dark_room/session.py')
    return version(parent.interface_signature(),make_session,TAG,files)
