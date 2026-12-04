"""Silent A20 candidate combining verified compact map, opening and combat decisions."""
from dataclasses import replace

from experiments.compact_frontier193.session import CompactPolicySession as OpeningPages
from experiments.neow_talk_mask193 import CompactPolicySession as OpeningLegality
from experiments.neow_transform_two193.session import CompactPolicySession as TransformEngine
from experiments.neow_maxhp193 import MaxHpMixin
from experiments.ordinary_death193.session import SettledSession
from experiments.paired_compact193 import MapCountSession
from experiments.paired_compact193.entry_counters import InitialTurnCountsSession
from experiments.public_hand_fees.session import SUFFIX
from silent_env.interface import InterfaceMismatch

FEATURE = "+neow-transform-two-grid-v1+neow-free-maxhp-leave-v1"

class DecisionEngine(MaxHpMixin,TransformEngine):
    """One backing game for both the opening deck transformation and the free max-HP blessing."""

class DecisionSession(OpeningPages):
    def __init__(self, backing):
        if not isinstance(backing,DecisionEngine):
            raise InterfaceMismatch("A193 backing with accepted opening transactions required")
        super().__init__(backing,require_settlement=False)
        self.pages=SettledSession(delegate=self.pages,backing=backing)

    def _publish(self, frame):
        result=super()._publish(frame)
        version=result.state.state_version.removesuffix(SUFFIX)+FEATURE+SUFFIX
        self._frame=replace(result,state=replace(result.state,state_version=version))
        return self._frame

def make_session(backing=None):
    engine=DecisionEngine() if backing is None else backing
    return InitialTurnCountsSession(MapCountSession(OpeningLegality(DecisionSession(engine))))

