"""Eleventh calibration candidate: native reward rows and a playable mid-fight Setup."""
from dataclasses import replace

from . import shrine_choices
from .combat_edges.boss_chest.session import LinkedKunaiMixin, project as project_chest
from .combat_rewards.potion_click import PotionRewardMixin, public_mask
from .combat_rewards.session import OrdinaryMonsterRewardMixin
from .hand_edges.session import attach as attach_hand
from .opening_inventory import version
from .transactions import configure

TAG = "+r7-physical-rewards-v11"


class Setup(LinkedKunaiMixin, PotionRewardMixin, OrdinaryMonsterRewardMixin, shrine_choices.Engine.setup_class):
    pass


class Engine(shrine_choices.Engine):
    setup_class = Setup


def make_engine(*, neow_curse_timing="settled"):
    return configure(Engine(neow_curse_timing=neow_curse_timing))


class Session(shrine_choices.Session):
    def _publish(self, frame):
        frame = public_mask(super()._publish(frame), self.engine)
        frame = project_chest(self.engine, frame)
        self._latest = replace(frame, state=replace(frame.state, state_version=frame.state.state_version + TAG))
        return self._latest


def assemble(engine, session_type):
    return attach_hand(shrine_choices.assemble(engine, session_type))


def make_session(engine=None):
    return assemble(make_engine() if engine is None else engine, Session)


def interface_signature():
    return version(shrine_choices.interface_signature(), make_session, TAG, (
        "physical_rewards.py", "combat_rewards/potion_click.py", "combat_rewards/session.py",
        "hand_edges/session.py", "combat_edges/boss_chest/session.py",
    ))
