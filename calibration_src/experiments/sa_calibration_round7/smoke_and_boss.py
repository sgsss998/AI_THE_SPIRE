"""After combat, settle a spent Smoke Bomb, a blocked boss purse, and an elite coin."""
from dataclasses import replace
from . import split_ending as parent
from .ordinary_rewards import session as rewards
from .deep_state.shape_blast import session as shapes
from .bonfire_offerings import Session as Projected
from .opening_inventory import version

TAG='+r7-smoke-and-boss-v63'

def make_engine(*,neow_curse_timing='settled'):
    return rewards.install(parent.make_engine(neow_curse_timing=neow_curse_timing))

class Session(Projected):
    def project(self,frame):
        f=rewards.project(frame,self.engine)
        return replace(f,state=replace(f.state,state_version=f.state.state_version+TAG))

def make_session(engine=None):
    engine=make_engine() if engine is None else engine
    return Session(shapes.attach(parent.make_session(engine)),engine)

def interface_signature():
    return version(parent.interface_signature(),make_session,TAG,('smoke_and_boss.py','ordinary_rewards/session.py',
                   'ordinary_rewards/after_smoke.cpp','deep_state/shape_blast/session.py'))
