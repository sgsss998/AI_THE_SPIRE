"""Ninth calibration candidate, covering opening gifts and post-combat transitions."""
from dataclasses import replace

from . import decisions, opening_inventory
from .combat_edges.residual.session import attach as attach_post_combat
from .combat_edges.session import attach as attach_split
from .event_rewards.gifts import GiftRewardMixin, project_bell
from .snake_belt.session import attach as attach_serpent
from .transactions import configure

TAG = "+r7-gifts-and-combat-v9"


class Setup(GiftRewardMixin, opening_inventory.Setup):
    pass


class Engine(opening_inventory.Engine):
    setup_class = Setup


def make_engine(*, neow_curse_timing="settled"):
    return configure(Engine(neow_curse_timing=neow_curse_timing))


class Session(opening_inventory.Session):
    def _publish(self, frame):
        frame = project_bell(super()._publish(frame))
        self._latest = replace(frame, state=replace(frame.state, state_version=frame.state.state_version + TAG))
        return self._latest


def make_session(engine=None):
    engine = make_engine() if engine is None else engine
    owner = attach_split(decisions.make_session(engine))
    return Session(attach_serpent(attach_post_combat(owner)), engine)


def interface_signature():
    return opening_inventory.version(opening_inventory.interface_signature(), make_session, TAG, (
        "gifts_and_combat.py", "event_rewards/gifts.py", "event_rewards/upgrades.py",
        "combat_edges/residual/session.py", "../../contracts/cards.json",
    ))
