"""Signed composition of proven permanent-card, combat picker, boss room, and Prism shop operations."""
from dataclasses import replace
from functools import lru_cache
from . import verified_wheel_and_fish as parent
from .ordinary_pairs import camp_cards,warcry
from .late_shops.prism import session as prism
from .deep_state.historical_routes.current.automaton import session as bronze
from .bonfire_offerings import Session as Projected
from .opening_inventory import version

TAG='+r7-physical-cards-and-bronze-rewards-v69'
checks=parent.checks
def make_engine(*,neow_curse_timing='settled'):
    e=parent.make_engine(neow_curse_timing=neow_curse_timing)
    return warcry.install(camp_cards.install(bronze.install(prism.install(e))))
class Session(Projected):
    def project(self,frame):
        f=bronze.project(frame,self.engine)
        return replace(f,state=replace(f.state,state_version=f.state.state_version+TAG))
def make_session(engine=None):
    e=make_engine() if engine is None else engine
    return Session(parent.make_session(e),e)
@lru_cache
def interface_signature():
    return version(parent.interface_signature(),make_session,TAG,('physical_cards_and_bronze.py','ordinary_pairs/camp_cards.py',
        'ordinary_pairs/warcry.py','late_shops/prism/session.py','late_shops/prism/slot.cpp','deep_state/historical_routes/current/automaton/session.py'))
