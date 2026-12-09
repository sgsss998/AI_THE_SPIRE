"""Bind all verified physical boss reward rows and the merchant's discount and upgrade effects."""
from dataclasses import replace
from . import merchant_and_matches as parent
from .late_shops.blacksmith import session as whetstone
from .late_shops.price_rules import session as prices
from .boss_award_menu import session as boss
from .bonfire_offerings import Session as Projected
from .opening_inventory import version

TAG="+r7-boss-and-prices-v56"


def make_engine(*,neow_curse_timing="settled"):
    return prices.install(whetstone.install(parent.make_engine(neow_curse_timing=neow_curse_timing)))


class Session(Projected):
    def project(self,frame):
        f=boss.project(frame,self.engine)
        return replace(f,state=replace(f.state,state_version=f.state.state_version+TAG))


def make_session(engine=None):
    engine=make_engine() if engine is None else engine
    return Session(parent.make_session(engine),engine)


def interface_signature():
    sources=("verified_boss_and_prices.py","boss_award_menu/session.py","late_shops/blacksmith/session.py",
             "late_shops/price_rules/session.py","late_shops/price_rules/ORIGINAL.json")
    return version(parent.interface_signature(),make_session,TAG,sources)
