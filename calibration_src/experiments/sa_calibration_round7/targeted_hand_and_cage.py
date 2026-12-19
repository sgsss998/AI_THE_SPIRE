"""Bind targeted hand potions and original permanent cards from the Empty Cage reward."""
from dataclasses import replace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from . import skull_decisions as parent,writing_and_card_potions as base,hand_potions_and_rewards as powers
from .deep_state.empty_cage import session as cage
from .deep_state.bronze_setup import session as setup
from .selection_inventory.targeted_belt import session as drinks
from .opening_inventory import version

TAG="+r7-targeted-hand-and-cage-v46"
build=_local_dependencies(powers.make_engine,REWARDS=base.rewards,drinks=drinks)


def make_engine(*,neow_curse_timing="settled"):
    engine=base.writing.install(build(neow_curse_timing=neow_curse_timing))
    return cage.install(parent.value_receipts.install(engine))


class Belt(powers.Session):
    project=_local_dependencies(powers.Session.project,REWARDS=base.rewards,drinks=drinks,TAG=powers.TAG+base.TAG)


class Session(parent.Session):
    def project(self,frame):
        current=super().project(frame)
        return replace(current,state=replace(current.state,state_version=current.state.state_version+TAG))


def make_session(engine=None):
    engine=make_engine() if engine is None else engine
    owner=powers.parent.parent.make_session(engine)
    belt=Belt(drinks.attach(setup.attach(owner),engine),engine)
    return Session(parent.skull.Session(belt,engine),engine)


def interface_signature():
    return version(parent.interface_signature(),make_session,TAG,("targeted_hand_and_cage.py",
        "deep_state/empty_cage/session.py","deep_state/bronze_setup/session.py","selection_inventory/targeted_belt/session.py",
        "selection_inventory/targeted_belt/install.py","selection_inventory/targeted_belt/targets.cpp",
        "selection_inventory/targeted_belt/schema.json","selection_inventory/targeted_belt/audit.py"))
