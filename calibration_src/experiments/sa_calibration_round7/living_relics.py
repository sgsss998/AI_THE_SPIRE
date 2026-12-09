"""Bind observable relic charges, physical hand items and Act III combat decisions."""
from dataclasses import replace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from . import targeted_hand_and_cage as parent
from . import skull_decisions as skull, writing_and_card_potions as writing, hand_potions_and_rewards as hand
from .angry_gremlins import session as angry
from .deep_state.ecto_boss import session as ecto
from .deep_state.blocked_loot import session as blocked
from .deep_state.shape_parties import session as shapes
from .selection_inventory.residual_potions import session as drinks
from .relic_switches import session as flags
from .opening_inventory import version

TAG = "+r7-living-relics-v47"
rewards = (*writing.rewards, ecto, blocked)
build = _local_dependencies(hand.make_engine, REWARDS=rewards, drinks=drinks)


def make_engine(*, neow_curse_timing="settled"):
    engine = writing.writing.install(build(neow_curse_timing=neow_curse_timing))
    return parent.cage.install(skull.value_receipts.install(engine))


class Belt(hand.Session):
    project = _local_dependencies(hand.Session.project, REWARDS=rewards, drinks=drinks, TAG=hand.TAG+writing.TAG)


class Session(parent.Session):
    def project(self, frame):
        result = flags.project(super().project(frame), self.engine)
        return replace(result, state=replace(result.state, state_version=result.state.state_version+TAG))


def make_session(engine=None):
    engine = make_engine() if engine is None else engine
    owner = hand.parent.parent.make_session(engine)
    owner = angry.attach(shapes.attach(parent.setup.attach(owner)))
    belt = Belt(drinks.attach(owner,engine),engine)
    return Session(skull.skull.Session(belt,engine),engine)


def interface_signature():
    files = ("living_relics.py","angry_gremlins/session.py","deep_state/ecto_boss/session.py",
        "deep_state/shape_parties/session.py","deep_state/blocked_loot/session.py",
        "relic_switches/flags.cpp","relic_switches/session.py")
    sources = {"selection_inventory/remaining_belt": ("session.py","effects.cpp","audit.py","schema.json"),
        "selection_inventory/residual_potions": ("session.py","effects.cpp","effects.py","delayed_memory.py","install.py","audit.py","schema.json")}
    return version(parent.interface_signature(),make_session,TAG,files+tuple(folder+"/"+f for folder, names in sources.items() for f in names))
