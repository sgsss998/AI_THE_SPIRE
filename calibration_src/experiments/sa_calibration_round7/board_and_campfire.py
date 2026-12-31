"""Twelfth calibration candidate: a physical event board, a thief wallet and a shifted campfire menu."""
from dataclasses import replace

from . import physical_rewards
from .combat_edges.boss_purse.session import SingleLooter, project
from .match_board.session import MatchInventoryMixin
from .smith_shift.session import ShiftedSmithMixin
from .transactions import configure
from .opening_inventory import version

TAG = "+r7-board-and-campfire-v12"


class Setup(SingleLooter, physical_rewards.Setup):
    pass


class Engine(MatchInventoryMixin, ShiftedSmithMixin, physical_rewards.Engine):
    setup_class = Setup


def make_engine(*, neow_curse_timing="settled"):
    return configure(Engine(neow_curse_timing=neow_curse_timing))


class Session(physical_rewards.Session):
    def _publish(self, frame):
        frame = project(self.engine, super()._publish(frame))
        self._latest = replace(frame, state=replace(frame.state, state_version=frame.state.state_version+TAG))
        return self._latest


def make_session(engine=None):
    return physical_rewards.assemble(make_engine() if engine is None else engine, Session)


def interface_signature():
    return version(physical_rewards.interface_signature(), make_session, TAG, (
        "board_and_campfire.py","combat_edges/boss_purse/session.py","match_board/session.py","smith_shift/session.py",
    ))
