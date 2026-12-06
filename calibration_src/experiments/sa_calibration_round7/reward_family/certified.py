"""Use original-game pickup effects to validate independent treasure and combat items."""
from experiments.reward_ui_adapter.adapter import Unsupported, require
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from ..combat_rewards import session as fight
from ..combat_rewards import expanded
from ..elite_loot import session as elite
from ..event_results import session as events
from ..linked_loot import chests
from ..special_loot import session as special

BLOODY = events.relic_id("BLOODY_IDOL")
PICKUP = events.PASSIVE | chests.COUNTERS | {events.relic_id("HAPPY_FLOWER"):1}
HOLDERS = fight.ALLOWED | set(PICKUP) | {events.relic_id(x) for x in (
    "CAPTAINS_WHEEL","DU_VU_DOLL","FACE_OF_CLERIC","HORN_CLEAT","ODD_MUSHROOM","PEAR","QUESTION_CARD",
)}


def held(v):
    items = events.relics(v)
    ids = {i for i,count in items}
    return 0<len(items)<40 and len(items)==len(ids) and ids<=HOLDERS and not ids & {BLOODY,fight.ECTO}


chest_opened = _local_dependencies(chests.legacy.opening,initial_inventory=held)
combat_ended = _local_dependencies(fight.ended,inventory=held)


class Treasure(chests.Chest):
    __init__ = _local_dependencies(chests.Chest.__init__,COUNTERS=PICKUP)
    step = _local_dependencies(chests.Chest.step,COUNTERS=PICKUP)


class Elite(elite.EliteLoot):
    _read = _local_dependencies(elite.EliteLoot._read,DROPS=set(events.PASSIVE) | {elite.WHET})

    def __init__(self,provider,core):
        self.provider,self.core,self.p = provider,core,provider.peek()
        self.rows = self._read()
        v = self.p.base
        changed = {fight.SOZU,fight.CERAMIC,fight.BUSTED,special.BOWL,special.WHEEL}
        require(held(v) and not set(dict(events.relics(v))) & changed and
                sorted(int(r[0]) for r in self.rows) in ([1,1,1,2,4,6],[1,1,1,2,3,4,6]),
                "Expected a single independently claimable elite relic and card bundle")
        self.bundle,self.memory,self.active = None,set(),True
        self._publish()


class Controls(fight.Controls):
    _rows = _local_dependencies(fight.Controls._rows,inventory=held)


class Battle(expanded.Rewards):
    __init__ = _local_dependencies(expanded.Rewards.__init__,Controls=Controls)


class Discard(fight.MonsterDiscard):
    _bindings = _local_dependencies(fight.DiscardReward._bindings,allowed_inventory=held)


class CertifiedRewardsMixin:
    def _capture(self,source):
        before = self._prior
        f = super()._capture(source)
        if (not before or self._reward is not None or f.page!="REWARD_UNVERIFIED" or source.done
                or before.engine_steps+1!=source.engine_steps):
            return f
        v,w = before.state.vector,source.state.vector
        try:
            if chest_opened(before,source):
                self._reward = Treasure(self._provider,self._delegate)
            elif (v[5:10]==(20,9,1,4,0) and w[5:10]==(20,2,0,4,0) and v[3:6]==w[3:6]
                    and events.deck(v)==events.deck(w) and [k for k,c in events.relics(v)]==[k for k,c in events.relics(w)]):
                self._reward = Elite(self._provider,self._delegate)
            elif combat_ended(before,source):
                if special.BOWL in dict(events.relics(w)) or special.WHEEL in dict(events.relics(w)):
                    require(not set(dict(events.relics(w))) & {fight.CERAMIC,fight.SOZU,fight.BUSTED},
                            "Card bundle has additional pickup effects")
                    self._reward = special.SpecialLoot(self._provider,self._delegate)
                else:
                    self._reward = Discard(Battle(self._provider),self._delegate)
            else:
                return f
        except Unsupported:
            return f
        return super()._capture(source)
