"""Credit only the amounts held by thieves that died, keeping ordinary gold independent."""
from experiments.reward_ui_adapter.adapter import Unsupported, require
from ..combat_rewards import session as ordinary
from ..death_family.thief_rewards.observation.build import observer
from ..death_family import session as combat
from ..event_results import session as events
from ..linked_loot.purse import Amounts, LooterLoot
from .certified import Controls, held

THIEVES = {combat.MONSTERS[name]+1 for name in ("LOOTER","MUGGER")}
CLERIC = events.relic_id("FACE_OF_CLERIC")


class ReturnedGold(LooterLoot):
    def __init__(self, provider, core, owed):
        self.provider,self.core,self.p = provider,core,provider.peek()
        self.layout = object.__new__(Controls)
        self.layout.provider,self.layout.baseline = provider,ordinary.event_ids(self.p.base)
        self.rows = self._read()
        count = 1 if ordinary.BUSTED in dict(events.relics(self.p.base)) else 3
        kinds = [r[0] for r in self.rows]
        require(kinds[:2]==[4,4] and self.rows[0][1]==owed>0 and kinds.count(4)==2 and kinds.count(1)==count
                and kinds.count(3)<=1 and kinds[-1]==6 and kinds.count(6)==1,"Unidentified gold or card reward")
        self.amounts = Amounts(provider,owed,self.rows[1][1])
        self.bundle,self.memory,self.active = None,set(),True
        self._publish()


def earned(before,after,observed,env):
    if before is None or observed is None or before.done or after.done:
        return None
    v,w = before.state.vector,after.state.vector
    tick,floor,ids,amounts = observed
    if (after.engine_steps!=tick+1 or before.engine_steps!=tick or v[3]!=floor or v[3:6]!=w[3:6]
            or v[6:10]!=(9,1,5,0) or w[6:10]!=(2,0,5,0) or w[0]<=0
            or w[1]!=v[1]+int(CLERIC in dict(events.relics(v))) or events.deck(v)!=events.deck(w)
            or not held(w) or v[32:112:2]!=w[32:112:2]):
        return None
    proof = combat.r3.ordinary.observer().inspect(env)
    actors = proof["rows"]
    if (proof["steps"]!=after.engine_steps or proof["in_battle"] or proof["alive"] or proof["queue"]
            or proof["card_queue"] or len(actors)!=len(ids) or proof["physical_order"]!=list(range(len(ids)))):
        return None
    total = 0
    for ident,m,amount in zip(ids,actors,amounts,strict=True):
        if (ident!=combat.MONSTERS[m["id"]]+1 or m["targetable"] or m["half_dead"]
                or (m["hp"]>0)!=bool(m["escaping"]) or amount<0):
            return None
        if ident in THIEVES and m["hp"]==0 and not m["escaping"]:
            total+=amount
    return total


class ReturnedGoldMixin:
    def _capture(self,source):
        before = self._prior
        witnessed = getattr(self,"_last_fight_purses",None)
        self._last_fight_purses = None
        f = super()._capture(source)
        v = source.state.vector
        if not self._ordinary_run or source.done:
            return f
        if self._reward is None and f.page=="REWARD_UNVERIFIED":
            total = earned(before,source,witnessed,self._provider.backend._env)
            if total:
                try:
                    self._reward=ReturnedGold(self._provider,self._delegate,total)
                except Unsupported:
                    return f
                return super()._capture(source)
        if v[6:10]==(9,1,5,0):
            ids=tuple(int(v[i]) for i in range(993,1253,52))
            if THIEVES.intersection(ids):
                size=next((j for j,x in enumerate(ids) if x==0),len(ids))
                if any(ids[size:]):
                    return f
                amounts=observer().values(self._provider.backend._env,source.engine_steps,ids)
                self._last_fight_purses=(source.engine_steps,v[3],ids[:size],amounts[:size])
        return f
