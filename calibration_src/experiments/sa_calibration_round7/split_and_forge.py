"""Recover physical slime parents, late combat settlements and typed merchant gifts."""
from dataclasses import replace
from . import reward_changes_and_payment as parent
from .split_objects import session as slime
from .deep_state.darkling_strike import session as strike
from .deep_state.hourglass_shapes import session as hourglass
from .late_shops.typed_gifts import session as goods
from .shop_orrery import session as merchant
from .bonfire_offerings import Session as Projected
from .opening_inventory import version

TAG="+r7-split-and-forge-v61"

def make_engine(*,neow_curse_timing="settled"):
    return goods.install(strike.install(parent.make_engine(neow_curse_timing=neow_curse_timing)))

class Session(Projected):
    def project(self,frame):
        f=merchant.project(strike.project(frame,self.engine),self.engine)
        return replace(f,state=replace(f.state,state_version=f.state.state_version+TAG))

def make_session(engine=None):
    engine=make_engine() if engine is None else engine
    owner=hourglass.attach(slime.attach(parent.make_session(engine)))
    return Session(slime.Hallway(owner,engine),engine)

def interface_signature():
    files=("split_and_forge.py","split_objects/session.py","deep_state/darkling_strike/session.py",
           "deep_state/hourglass_shapes/session.py","late_shops/typed_gifts/session.py")
    return version(parent.interface_signature(),make_session,TAG,files)
