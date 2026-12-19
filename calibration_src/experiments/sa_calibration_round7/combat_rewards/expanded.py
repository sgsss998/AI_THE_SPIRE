"""Additional original relic holders observed on the archived Slime Boss route."""
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from experiments.reward_ui_adapter.adapter import RewardSession,Unsupported
from . import session as base

ALLOW=base.ALLOWED|{base.events.relic_id('HORN_CLEAT'),base.events.relic_id('ODD_MUSHROOM')}
inventory=_local_dependencies(base.inventory,ALLOWED=ALLOW)
ended=_local_dependencies(base.ended,inventory=inventory)


class Controls(base.Controls):
    _rows=_local_dependencies(base.Controls._rows,inventory=inventory)


class Rewards(base.MonsterReward):
    def __init__(self,provider):
        self.checked=Controls(provider)
        RewardSession.__init__(self,self.checked)


class Discard(base.MonsterDiscard):
    _bindings=_local_dependencies(base.DiscardReward._bindings,allowed_inventory=inventory)


class AdditionalMonsterRewards:
    def _capture(self,source):
        before=self._prior
        out=super()._capture(source)
        if out.page=='REWARD_UNVERIFIED' and self._reward is None and ended(before,source):
            try:
                self._reward=Discard(Rewards(self._provider),self._delegate)
            except Unsupported:
                return out
            return super()._capture(source)
        return out
