"""Bind the rare card bundle, gold, potion and route into an Act I/II boss chest."""
from experiments.reward_ui_adapter.adapter import Unsupported,require
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from ..special_loot import session as ordinary
from ..combat_rewards.session import inventory
from ..event_results.session import relic_id, relics

BOSS_ROOM=7
BOSS_TREASURE=8
AWARD_CHANGERS={relic_id(x) for x in ("ECTOPLASM","CERAMIC_FISH","SOZU","PRAYER_WHEEL","BUSTED_CROWN")}


def validated(packet,provider):
    rows=ordinary.rows_for(packet,provider,rooms=(BOSS_ROOM,))
    require(packet.base[4] in (1,2) and inventory(packet.base) and not AWARD_CHANGERS.intersection(dict(relics(packet.base))),
            "Unverified boss award modifier")
    return rows


class BossReward(ordinary.SpecialLoot):
    __init__=_local_dependencies(ordinary.SpecialLoot.__init__,rows_for=validated)

    def _read(self):
        return validated(self.p,self.provider)

    def step(self,aid,*,token):
        if self.choices.get(aid,(None,))[0]!="proceed":
            return super().step(aid,token=token)
        require(self.active and self.token==token and self.p==self.provider.peek(),"Expired boss award")
        _,j=self.choices[aid]
        before=self.p
        after=self.provider.step(81+j)
        a,b=before.base,after.base
        require(after.step_count==before.step_count+1 and b[:3]==a[:3] and b[3]==a[3]+1
                and b[4:6]==a[4:6] and b[6:10]==(3,0,BOSS_TREASURE,0) and b[12:15]==a[12:15]
                and b[16:24]==a[16:24] and b[32:112]==a[32:112] and b[706:898]==a[706:898],
                "Leaving boss rewards changed inventory or skipped the relic chest")
        self.p=after
        self.active=False


class BossVictoryMixin:
    def _capture(self, source):
        before=self._prior
        if isinstance(self._reward,BossReward) and not self._reward.active and source.state.vector[6:9]==(3,0,BOSS_TREASURE):
            self._reward=None
        frame=super()._capture(source)
        if (not before or self._reward is not None or frame.page!="REWARD_UNVERIFIED" or source.done
                or before.state.vector[6:9]!=(9,1,BOSS_ROOM) or source.state.vector[6:9]!=(2,0,BOSS_ROOM)
                or before.engine_steps+1!=source.engine_steps or before.state.vector[3:6]!=source.state.vector[3:6]
                or not source.state.vector[0]):
            return frame
        try:
            reward=BossReward(self._provider,self._delegate)
        except Unsupported:
            return frame
        self._reward=reward
        return super()._capture(source)
