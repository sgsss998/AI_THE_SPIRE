"""Fourteenth calibration candidate: both archived Act I boss paths through death."""
from dataclasses import replace

from . import board_and_campfire, decision_details, physical_rewards
from .combat_edges.guardian.session import Final, attach as attach_guardian
from .combat_rewards.ambush import Ambush
from .combat_rewards.expanded import AdditionalMonsterRewards
from .combat_rewards.mushroom_reward import MushroomRewardMixin
from .combat_rewards.split_boss import attach as attach_slime_boss
from .opening_inventory import version
from .transactions import configure

TAG = "+r7-guardian-and-slime-boss-v14"


class Setup(MushroomRewardMixin, AdditionalMonsterRewards, board_and_campfire.Setup):
    pass


class Engine(board_and_campfire.Engine):
    setup_class = Setup


def make_engine(*, neow_curse_timing="settled"):
    return configure(Engine(neow_curse_timing=neow_curse_timing))


class Session(decision_details.Session):
    @staticmethod
    def stamp(frame):
        return replace(frame,state=replace(frame.state,state_version=frame.state.state_version+TAG))

    def reset(self,*args,**kwargs):
        return self.stamp(super().reset(*args,**kwargs))

    def reset_fixture(self,*args,**kwargs):
        return self.stamp(super().reset_fixture(*args,**kwargs))

    def step(self,*args,**kwargs):
        return self.stamp(super().step(*args,**kwargs))


def assemble(engine):
    owner=physical_rewards.assemble(engine,board_and_campfire.Session)
    return Final(Ambush(attach_guardian(attach_slime_boss(owner))),engine)


def make_session(engine=None):
    engine=make_engine() if engine is None else engine
    return Session(assemble(engine),engine)


def interface_signature():
    return version(decision_details.interface_signature(),make_session,TAG,(
        "first_act_bosses.py","combat_edges/guardian/session.py","combat_rewards/expanded.py",
        "combat_rewards/ambush.py","combat_rewards/split_boss.py","combat_rewards/mushroom_reward.py",
    ))
