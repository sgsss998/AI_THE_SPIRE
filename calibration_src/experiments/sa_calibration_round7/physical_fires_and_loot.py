"""Finish empty-hand Purity, retain bottled Smith targets, and compose independent reward choices."""
from dataclasses import replace
from . import shop_gifts_and_pickers as parent
from .bonfire_colorless.purity_empty import session as purity
from .bonfire_colorless.smith import session as smith
from .conditional_loot import session as loot
from .bonfire_offerings import Session as Projected
from .opening_inventory import version

TAG = "+r7-physical-fires-and-loot-v59"

def make_engine(*,neow_curse_timing="settled"):
    engine = parent.make_engine(neow_curse_timing=neow_curse_timing)
    return loot.install(purity.install(smith.install(engine)))

class Session(Projected):
    def project(self,frame):
        return replace(frame,state=replace(frame.state,state_version=frame.state.state_version+TAG))

def make_session(engine=None):
    engine=make_engine() if engine is None else engine
    return Session(parent.make_session(engine),engine)

def interface_signature():
    files=("physical_fires_and_loot.py","conditional_loot/session.py","bonfire_colorless/smith/session.py",
           "bonfire_colorless/purity_empty/session.py")
    return version(parent.interface_signature(),make_session,TAG,files)
