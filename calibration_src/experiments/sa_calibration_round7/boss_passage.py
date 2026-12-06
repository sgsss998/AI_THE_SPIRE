"""Act I and II victory awards plus explicit boss chest controls."""
from dataclasses import replace
from . import reward_recovery as parent
from .boss_victory.chest import BossChestMixin
from .boss_victory.session import BossVictoryMixin

TAG = "+r7-boss-passage-v16"


class Setup(BossVictoryMixin, parent.Setup):
    pass


class Engine(BossChestMixin, parent.Engine):
    setup_class = Setup


def make_engine(*, neow_curse_timing="settled"):
    return parent.parent.configure(Engine(neow_curse_timing=neow_curse_timing))


class Session(parent.Session):
    @staticmethod
    def stamp(frame):
        frame = parent.Session.stamp(frame)
        return replace(frame,state=replace(frame.state,state_version=frame.state.state_version+TAG))


def make_session(engine=None):
    engine = make_engine() if engine is None else engine
    return Session(parent.assemble(engine),engine)


def interface_signature():
    return parent.parent.version(parent.interface_signature(),make_session,TAG,(
        "boss_passage.py","boss_victory/session.py","boss_victory/chest.py",
    ))
