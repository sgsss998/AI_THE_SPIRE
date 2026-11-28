"""Compose the verified reward, Looter and ordinary combat death controls."""
from dataclasses import replace

from . import first_act_bosses as parent
from .combat_edges.last_stops.session import attach
from .elite_loot.session import EliteLootMixin
from .linked_loot.purse import LooterMixin
from .special_loot.session import SpecialLootMixin
from .special_loot.smoke import SmokeLootMixin

TAG = "+r7-reward-recovery-v15"


class Setup(LooterMixin, EliteLootMixin, SmokeLootMixin, SpecialLootMixin, parent.Setup):
    pass


class Engine(parent.Engine):
    setup_class = Setup


def make_engine(*, neow_curse_timing="settled"):
    return parent.configure(Engine(neow_curse_timing=neow_curse_timing))


class Session(parent.Session):
    @staticmethod
    def stamp(frame):
        frame = parent.Session.stamp(frame)
        return replace(frame, state=replace(frame.state, state_version=frame.state.state_version + TAG))


def assemble(engine):
    return attach(parent.assemble(engine))


def make_session(engine=None):
    engine = make_engine() if engine is None else engine
    return Session(assemble(engine), engine)


def interface_signature():
    return parent.version(parent.interface_signature(), make_session, TAG, (
        "reward_recovery.py", "combat_edges/last_stops/session.py", "elite_loot/session.py",
        "linked_loot/purse.py", "special_loot/session.py", "special_loot/smoke.py",
    ))
