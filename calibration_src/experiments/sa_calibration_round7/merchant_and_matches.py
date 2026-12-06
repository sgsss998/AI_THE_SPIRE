"""Whole original matching grids, countered shop relics, upgraded shelf cards and physical slime splits."""
from dataclasses import replace
from . import shop_and_shrine as parent
from .match_inventory import session as matching
from .late_shops.special_values import session as counters
from .late_shops.egg_shelves import session as eggs
from .deep_state.slime_split_bomb import session as bomb
from .deep_state.slime_crossing import session as crossing
from .bonfire_offerings import Session as Projected
from .opening_inventory import version

TAG="+r7-merchant-and-matches-v55"


def make_engine(*,neow_curse_timing="settled"):
    master=parent.make_engine(neow_curse_timing=neow_curse_timing)
    return matching.install(eggs.install(counters.install(master)))


class Session(Projected):
    def project(self,frame):
        return replace(frame,state=replace(frame.state,state_version=frame.state.state_version+TAG))


def make_session(engine=None):
    engine=make_engine() if engine is None else engine
    return Session(crossing.attach(bomb.attach(parent.make_session(engine)),engine),engine)


def interface_signature():
    files=("merchant_and_matches.py","match_inventory/session.py","late_shops/special_values/session.py",
        "late_shops/special_values/ORIGINAL.json","late_shops/egg_shelves/session.py","deep_state/slime_split_bomb/session.py",
        "deep_state/slime_crossing/session.py")
    return version(parent.interface_signature(),make_session,TAG,files)
