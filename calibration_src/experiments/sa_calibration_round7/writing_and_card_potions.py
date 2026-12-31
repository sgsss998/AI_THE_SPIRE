"""Integrate physical Ancient Writing targets and card-producing potions into the reviewed engine."""
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from . import hand_potions_and_rewards as previous
from .deep_state.ancient_writing import session as writing
from .development_rewards.late_gaps import coin_escape
from .selection_inventory.card_potions import session as drinks
from .opening_inventory import version

TAG="+r7-writing-and-card-potions-v44"
rewards=(*previous.REWARDS,coin_escape)
build=_local_dependencies(previous.make_engine,REWARDS=rewards,drinks=drinks)


def make_engine(*,neow_curse_timing="settled"):
    return writing.install(build(neow_curse_timing=neow_curse_timing))


class Session(previous.Session):
    project=_local_dependencies(previous.Session.project,REWARDS=rewards,drinks=drinks,TAG=previous.TAG+TAG)


def make_session(engine=None):
    engine=make_engine() if engine is None else engine
    return Session(drinks.attach(previous.parent.parent.make_session(engine),engine),engine)


def interface_signature():
    return version(previous.interface_signature(),make_session,TAG,("writing_and_card_potions.py",
        "deep_state/ancient_writing/session.py","development_rewards/late_gaps/coin_escape.py",
        "selection_inventory/card_potions/cards.cpp","selection_inventory/card_potions/audit.py",
        "selection_inventory/card_potions/session.py","selection_inventory/card_potions/schema.json"))
