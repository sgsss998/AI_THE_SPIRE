"""Combine verified original shop purchases with the physical receipts for Horn and Slime Boss."""
from dataclasses import replace
from functools import lru_cache
from . import complete_ordinary_parties as parent
from .ordinary_pairs import horn,poisoned_boss
from .late_shops.courier.supplies import session as supplies
from .late_shops.mixed_relics import session as goods
from .bonfire_offerings import Session as Projection
from .opening_inventory import version

TAG='+r7-horn-split-and-supplies-v67'
checks=parent.checks

def make_engine(*,neow_curse_timing='settled'):
    return goods.install(supplies.install(parent.make_engine(neow_curse_timing=neow_curse_timing)))

class Session(Projection):
    def project(self,f):
        return replace(f,state=replace(f.state,state_version=f.state.state_version+TAG))

def make_session(engine=None):
    engine=make_engine() if engine is None else engine
    return Session(poisoned_boss.attach(horn.attach(parent.make_session(engine))),engine)

@lru_cache
def interface_signature():
    return version(parent.interface_signature(),make_session,TAG,('settled_parties_and_shops.py','ordinary_pairs/horn.py',
        'ordinary_pairs/poisoned_boss.py','late_shops/courier/supplies/session.py','late_shops/mixed_relics/session.py'))
