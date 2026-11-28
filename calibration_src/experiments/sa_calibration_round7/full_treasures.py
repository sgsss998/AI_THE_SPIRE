"""Complete physical matching, transformation, and flask choices alongside ordinary relic loot."""
from dataclasses import replace

from . import followup_routes as parent
from .assemble_engine import factory
from .bottled_treasure import session as bottle
from .later_combat_rewards import session as loot
from .optional_transform_match import session as optional
from .opening_inventory import version
from .bonfire_offerings import Session as ProjectedSession

TAG="+r7-full-treasures-v38"


class Setup(bottle.BottleMixin,loot.LaterMixin,parent.Setup):
    pass


class Engine(parent.Engine):
    setup_class=Setup


build=factory(Engine)


def make_engine(*,neow_curse_timing="settled"):
    return bottle.install(build(neow_curse_timing=neow_curse_timing))


class Session(ProjectedSession):
    def project(self,frame):
        current=optional.project(bottle.project(loot.project(frame,self.engine),self.engine),self.engine)
        return replace(current,state=replace(current.state,state_version=current.state.state_version+TAG))


def make_session(engine=None):
    engine=make_engine() if engine is None else engine
    return Session(parent.make_session(engine),engine)


def interface_signature():
    return version(parent.interface_signature(),make_session,TAG,(
        "full_treasures.py","assemble_engine.py","bottled_treasure/session.py",
        "later_combat_rewards/session.py","later_combat_rewards/ORIGINAL.json","optional_transform_match/session.py",
    ))
