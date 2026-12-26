"""Size real card offers from Question Card and Busted Crown, and settle the Cleric's victory bonus."""
from dataclasses import replace
from experiments.reward_ui_adapter.adapter import Unsupported,require
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from ..boss_victory import session as boss
from ..combat_rewards import session as ordinary
from ..event_results import session as events
from ..special_loot import session as bundles
from . import certified
from .returned_gold import CLERIC

QUESTION = events.relic_id("QUESTION_CARD")
EXTRA = {events.relic_id(n) for n in ("LEES_WAFFLE","CLOCKWORK_SOUVENIR","STRIKE_DUMMY","HAND_DRILL","STRANGE_SPOON")}
inventory = _local_dependencies(certified.held,HOLDERS=certified.HOLDERS|EXTRA)
ending = _local_dependencies(ordinary.ended,inventory=inventory)


class CardBundle(bundles.SpecialLoot):
    def __init__(self,provider,core):
        self.provider,self.core,self.p = provider,core,provider.peek()
        self.rows=self._read()
        v=self.p.base
        held=dict(events.relics(v))
        count=max(1,3+int(QUESTION in held)-2*int(ordinary.BUSTED in held))
        groups=bundles.card_groups(self.rows)
        require(inventory(v) and not {ordinary.CERAMIC,ordinary.SOZU}.intersection(held) and
                groups==list(range(1+int(bundles.WHEEL in held))) and
                all(sum(x[0]==1 and x[3]==g for x in self.rows)==count for g in groups) and
                [x[3] for x in self.rows if x[0]==14]==(groups if bundles.BOWL in held else []),"Unexpected card reward groups")
        self.bundle,self.memory,self.active=None,set(),True
        self._publish()


valid_boss = _local_dependencies(boss.validated,inventory=inventory)


class BossAward(boss.BossReward):
    __init__=_local_dependencies(bundles.SpecialLoot.__init__,rows_for=valid_boss)

    def _read(self):
        return valid_boss(self.p,self.provider)


class CardBundleMixin:
    def _capture(self,source):
        before=self._prior
        frame=super()._capture(source)
        if (before is None or self._reward is not None or frame.page!="REWARD_UNVERIFIED" or source.done
                or before.engine_steps+1!=source.engine_steps):
            return frame
        v,w=before.state.vector,source.state.vector
        prior=before
        if CLERIC in dict(events.relics(v)) and w[1]==v[1]+1:
            prior=replace(before,state=replace(before.state,vector=(v[0],w[1],*v[2:])))
        try:
            if ending(prior,source):
                self._reward=CardBundle(self._provider,self._delegate)
            elif v[6:9]==(9,1,7) and w[6:9]==(2,0,7) and v[3:6]==w[3:6] and w[0]>0:
                self._reward=BossAward(self._provider,self._delegate)
            else:
                return frame
        except Unsupported:
            return frame
        return super()._capture(source)
