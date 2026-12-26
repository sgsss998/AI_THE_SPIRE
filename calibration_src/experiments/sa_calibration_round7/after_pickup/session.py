"""Account for newly held relics on subsequent rewards, including theft, escape and bottled cards."""
from dataclasses import replace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from experiments.reward_ui_adapter.adapter import Unsupported,require
from ..treasure_claims import session as chest
from ..combat_rewards import session as ordinary
from ..special_loot import session as cards
from ..elite_claims.session import EGGS,upgraded_rows
from ..event_results import session as events
from ..reward_family import returned_gold as money,certified
from ..linked_loot.bottle import observer as physical_deck
from ..reward_carry.tornado import R as TORNADO

def rid(n):return events.relic_id(n)
HOLDERS=certified.HOLDERS|set(EGGS)|{rid(k) for k in ('ORRERY','TINY_CHEST','BOTTLED_TORNADO','BOTTLED_LIGHTNING','HAND_DRILL','STRIKE_DUMMY')}
def eligible(v):
    carried=events.relics(v);ids=dict(carried)
    return (0<len(ids)==len(carried)<40 and not set(ids)-HOLDERS and not set(ids)&{ordinary.CERAMIC,ordinary.SOZU,ordinary.ECTO,
            cards.BOWL,cards.WHEEL,rid('BLOODY_IDOL')})
ended=_local_dependencies(ordinary.ended,inventory=eligible)
earned=_local_dependencies(money.earned,held=eligible)
class Physical(ordinary.Controls):
    _rows=_local_dependencies(ordinary.Controls._rows,inventory=eligible)
class Recovered(money.ReturnedGold):
    __init__=_local_dependencies(money.ReturnedGold.__init__,Controls=Physical)

class Ordinary(cards.SpecialLoot):
    def __init__(self,provider,core,escaped):
        self.provider,self.core,self.p=provider,core,provider.peek();v=self.p.base
        held=dict(events.relics(v));self.rows=self._read()
        ks=[x[0] for x in self.rows];n=max(1,3+int(rid('QUESTION_CARD') in held)-2*int(ordinary.BUSTED in held))
        require(eligible(v) and ks.count(1)==n and ks.count(4)==int(not escaped) and ks.count(3)<=1
                and all(x[3]==0 for x in self.rows) and all(k in (1,3,4,6) for k in ks),'Unexpected new-inventory combat loot')
        if TORNADO in held:
            deck=physical_deck().deck(provider.backend._env);bottled=[j for j,c in enumerate(deck) if c[3]]
            require(len(bottled)==1 and events.TYPES[str(deck[bottled[0]][0]-1)]=='POWER','Expected persistent physical bottled power')
            self.bottled=bottled[0]
        else:self.bottled=None
        self.bundle,self.memory,self.active=None,set(),True;self._publish()
    def _read(self):
        rs=cards.rows_for(self.p,self.provider)
        require(rs==upgraded_rows(rs,dict(events.relics(self.p.base))),'Physical reward preview disagreed with the held egg')
        return rs
    def step(self,a,*,token):
        result=super().step(a,token=token)
        if self.bottled is not None:
            loc=[j for j,c in enumerate(physical_deck().deck(self.provider.backend._env)) if c[3]]
            require(loc==[self.bottled],'Reward disturbed the already bottled card')
        return result

def dream_check(v,w,kind,item,st,post):
    if kind=='relic' and item==rid('DREAM_CATCHER'):
        return w[:6]==v[:6] and v[10:23]==w[10:23] and w[23]==v[23]+1 and w[24:26]==v[24:26] and chest.relics(w)==chest.relics(v)+((item,0),) and chest.deck(w)==chest.deck(v) and st==post
    return chest.receipt(v,w,kind,item,st,post)
class Dream(chest.Treasure):
    __init__=_local_dependencies(chest.Treasure.__init__,PAYLOAD={rid('DREAM_CATCHER')})
    step=_local_dependencies(chest.Treasure.step,receipt=dream_check)
    _publish=_local_dependencies(chest.Treasure._publish,receipt=dream_check)

class PickupMixin:
    def _capture(self,source):
        before=self._prior;watch=getattr(self,'_pickup_purses',None);self._pickup_purses=None
        f=super()._capture(source);v=source.state.vector
        if self._ordinary_run and not source.done and v[6:10]==(9,1,5,0):
            ids=tuple(int(v[i]) for i in range(993,1253,52));size=next((i for i,x in enumerate(ids) if not x),len(ids))
            if money.THIEVES.intersection(ids) and not any(ids[size:]):
                amounts=money.observer().values(self._provider.backend._env,source.engine_steps,ids)
                self._pickup_purses=(source.engine_steps,v[3],ids[:size],amounts[:size])
        if not before or f.page!='REWARD_UNVERIFIED' or self._reward is not None or source.done:return f
        env=self._provider.backend._env
        try:
            if chest.opened(before,source):self._reward=Dream(self._provider,self._delegate)
            elif ended(before,source):
                owed=earned(before,source,watch,env)
                if owed:
                    self._reward=Recovered(self._provider,self._delegate,owed)
                else:
                    proof=money.combat.r3.ordinary.observer().inspect(env)
                    escaped=(proof['rows'] and all(x['escaping'] and x['hp']>0 and not x['targetable'] for x in proof['rows']))
                    require(proof['steps']==source.engine_steps and not proof['in_battle'] and not proof['alive'] and not proof['queue']
                            and not proof['card_queue'],'Pending combat settlement')
                    self._reward=Ordinary(self._provider,self._delegate,escaped)
            else:return f
        except Unsupported:return f
        return super()._capture(source)

def project(f,engine):
    f=chest.project(f,engine)
    if f.page not in ('COMBAT_REWARD','CARD_REWARD') or set(f.action_gaps)-{'native_reward_legal_oracle_partial'}:return f
    control=engine._inner.delegate._reward
    if not isinstance(control,(Ordinary,Recovered)) or not control.active or control.p.step_count!=f.engine_steps:return f
    mask=control.frame().policy
    if not mask.unknown_actions and set(control._actions)=={i for i,a in enumerate(f.supported_actions) if a}:
        return replace(f,policy_mask=f.supported_actions,action_gaps=())
    return f
