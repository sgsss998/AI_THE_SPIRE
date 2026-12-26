"""Bind the original merchant's relic sale, colorless bonfire offerings, and City combat casualties."""
from dataclasses import replace
from . import exhausted_and_bottled as parent
from .bonfire_colorless import session as bonfire
from .late_shops import session as shop
from .deep_state.city_victims import session as victims
from .bonfire_offerings import Session as Projected
from .opening_inventory import version

TAG="+r7-shop-and-shrine-v54"


def make_engine(*,neow_curse_timing="settled"):
    base=parent.make_engine(neow_curse_timing=neow_curse_timing)
    return shop.install(bonfire.install(base))


class Session(Projected):
    def project(self,frame):
        view=shop.project(frame,self.engine)
        return replace(view,state=replace(view.state,state_version=view.state.state_version+TAG))


def make_session(engine=None):
    engine=make_engine() if engine is None else engine
    return Session(victims.attach(parent.make_session(engine)),engine)


def interface_signature():
    return version(parent.interface_signature(),make_session,TAG,("shop_and_shrine.py","bonfire_colorless/session.py",
        "bonfire_colorless/RETAIL_CARDS.json","late_shops/session.py","late_shops/PERMISSIONS.json","deep_state/city_victims/session.py"))
