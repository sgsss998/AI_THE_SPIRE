"""Resolve indexed reward purses, hand choices and third-act targets against the current physical frame."""
from dataclasses import replace
from . import full_treasures as parent
from .assemble_engine import factory
from .bonfire_offerings import Session as ProjectedSession
from .deep_state.regrow import session as regrow, shapes
from .development_rewards import session as rewards
from .event_inventory import serpent
from .opening_inventory import version
from .selection_inventory import session as hand

TAG="+r7-city-inventory-v39"

class Setup(rewards.DevelopmentMixin,parent.Setup):
    pass

class Engine(parent.Engine):
    setup_class=Setup

build=factory(Engine)

def make_engine(*,neow_curse_timing="settled"):
    return parent.bottle.install(build(neow_curse_timing=neow_curse_timing))

class Session(ProjectedSession):
    def project(self,frame):
        current=hand.project(rewards.project(frame,self.engine),self.engine)
        return replace(current,state=replace(current.state,state_version=current.state.state_version+TAG))

def make_session(engine=None):
    engine=make_engine() if engine is None else engine
    owner=shapes.attach(regrow.attach(serpent.attach(parent.make_session(engine))))
    return Session(owner,engine)

def interface_signature():
    return version(parent.interface_signature(),make_session,TAG,(
        "city_inventory.py","development_rewards/session.py","development_rewards/RULES.json","event_inventory/serpent.py",
        "selection_inventory/session.py","deep_state/regrow/session.py","deep_state/regrow/shapes.py",
    ))
