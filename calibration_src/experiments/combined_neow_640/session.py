"""Combine the two source-bound Neow cases with the same boss reward engine and its A193 outputs."""
from dataclasses import replace
from experiments.neow_gold_removal_640.session import GoldRemovalMixin
from experiments.neow_reward_640.session import CursedRareMixin,bind_rules
from experiments.neow_reward_640.mask import CurseMaskSession
from experiments.public_hand_fees.session import SUFFIX
from silent_env.silent_a20 import PolicyEngine,make_session as ordinary


class NeowEngine(GoldRemovalMixin,CursedRareMixin,PolicyEngine):
    def __init__(self):
        super().__init__()
        bind_rules(self)

    def _sync(self,frame,proof):
        actual=super()._sync(frame,proof)
        version=actual.state.state_version.removesuffix(SUFFIX)+"+settled-neow-curse-and-all-gold-purge-v1"+SUFFIX
        self._current=replace(actual,state=replace(actual.state,state_version=version))
        return self._current


def make_session(engine=None):
    return CurseMaskSession(ordinary(NeowEngine() if engine is None else engine))
