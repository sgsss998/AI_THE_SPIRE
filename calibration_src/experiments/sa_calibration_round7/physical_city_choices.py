"""Resolve targeted attack cards, relic-sensitive pairs, and original card returns after poison."""
from dataclasses import replace
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from . import card_screen_inventory as parent
from . import city_inventory, city_and_shrines, followup_routes, full_treasures, combat_targets_and_loot
from .assemble_engine import factory
from .bonfire_offerings import Session as Projected
from .deep_state.collector import with_torches
from .deep_state.orb_turn import session as orb
from .development_rewards.extra import session as extra
from .draw_attack.session import AttackPicker
from .match_relics.session import MatchRelics
from .opening_inventory import version

TAG="+r7-physical-city-choices-v41"

class Engine(AttackPicker,MatchRelics,parent.Engine):
    pass

build=factory(Engine)

def make_engine(*,neow_curse_timing="settled"):
    legacy=parent.parent.parent.bottle.install(build(neow_curse_timing=neow_curse_timing))
    return extra.install(parent.deep_rewards.install(legacy))

def _factory(stage,previous):
    return _local_dependencies(stage,parent=SimpleNamespace(make_session=previous))

v30=_local_dependencies(with_torches.v30,orb_death=orb)
v31=_factory(with_torches.v31,v30)
v32=_factory(with_torches.v32,v31)
city=_factory(with_torches.assemble,v32)

class Session(Projected):
    def project(self,frame):
        current=extra.project(frame,self.engine)
        return replace(current,state=replace(current.state,state_version=current.state.state_version+TAG))

def make_session(engine=None):
    engine=make_engine() if engine is None else engine
    targets=combat_targets_and_loot
    base=targets.Session(targets.powers.attach(targets.dome.attach(city(engine))),engine)
    bound=followup_routes.descendants.attach(followup_routes.discards.attach(base),engine)
    observed=city_and_shrines.Session(city_and_shrines.previous.Session(bound,engine),engine)
    loot=full_treasures.Session(followup_routes.Session(observed,engine),engine)
    current=city_inventory.shapes.attach(city_inventory.regrow.attach(city_inventory.serpent.attach(loot)))
    return Session(parent.Session(city_inventory.Session(current,engine),engine),engine)

def interface_signature():
    return version(parent.interface_signature(),make_session,TAG,(
        "physical_city_choices.py","draw_attack/session.py","draw_attack/positions.cpp","match_relics/session.py",
        "development_rewards/extra/session.py","deep_state/orb_turn/session.py",
    ))
