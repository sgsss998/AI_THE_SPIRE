"""One S3118/A193 policy session for Silent A20 and its verified public transitions."""
from dataclasses import replace

from experiments.compact_decisions193 import (DecisionEngine as ParentEngine, DecisionSession,
    OpeningLegality, InitialTurnCountsSession)
from experiments.common_relic193.session import CommonRelicMixin, FEATURE as RELIC
from experiments.grid_sources193 import RemovalMixin
from experiments.reward_sources193 import RewardSourcesMixin, RewardSourceSession
from experiments.death_semantics193 import SettledSession
from experiments.public_hand_fees.session import SUFFIX
from .maps import OpeningMap

class DecisionEngine(RemovalMixin,CommonRelicMixin,RewardSourcesMixin,ParentEngine):
    """The visible choice, on-acquire effect, and reward receipt all refer to the same backing game."""

class TransitionSession(DecisionSession):
    def __init__(self,backing):
        super().__init__(backing)
        self.pages=SettledSession(delegate=self.pages._parent,backing=backing)

    def _publish(self,frame):
        result=super()._publish(frame)
        version=result.state.state_version.removesuffix(SUFFIX)+RELIC+'+permanent-removals-v1'+SUFFIX
        self._frame=replace(result,state=replace(result.state,state_version=version))
        return self._frame

def make_session(backing=None):
    backing=DecisionEngine() if backing is None else backing
    if not isinstance(backing,DecisionEngine):
        raise TypeError('Expected the combined A193 backing')
    return RewardSourceSession(InitialTurnCountsSession(OpeningMap(OpeningLegality(TransitionSession(backing)))))
