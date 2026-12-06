"""Settle elite relics, pre-existing card offers and their separate alternative choices."""
from dataclasses import replace
from experiments.reward_ui_adapter.adapter import Unsupported,require
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from ..elite_loot import session as base
from ..event_results import session as game
from ..special_loot import session as cards
from ..combat_rewards.session import ECTO,SOZU,CERAMIC,BUSTED
from ..treasure_claims.session import TINY

EGGS={game.relic_id(n):t for n,t in [('FROZEN_EGG','POWER'),('MOLTEN_EGG','ATTACK'),('TOXIC_EGG','SKILL')]}
COUNTERS=(game.PASSIVE|{k:0 for k in EGGS}|{game.relic_id(n):0 for n in ('THE_COURIER','DARKSTONE_PERIAPT','WHITE_BEAST_STATUE')}
          |{TINY:1,game.relic_id('HAPPY_FLOWER'):1,game.relic_id('INK_BOTTLE'):1,game.relic_id('SUNDIAL'):1})
DROPS=set(COUNTERS)
BLOCKED={ECTO,CERAMIC,game.relic_id('BLOODY_IDOL'),cards.BOWL,game.relic_id('PRISMATIC_SHARD')}
def upgraded_rows(rows,items):
    types={t for k,t in EGGS.items() if k in items}
    return [(*x[:2],1,*x[3:]) if x[0]==1 and game.TYPES[str(int(x[1])-1)] in types else x for x in rows]


class Elite(base.EliteLoot):
    _physical=_local_dependencies(base.EliteLoot._read,DROPS=DROPS)
    def _read(self):
        return upgraded_rows(self._physical(),dict(game.relics(self.p.base)))

    def __init__(self,provider,core):
        self.provider,self.core,self.p=provider,core,provider.peek()
        self.rows=self._read();v=self.p.base;held=dict(game.relics(v))
        count=max(1,3+int(game.relic_id('QUESTION_CARD') in held)-2*int(BUSTED in held))
        kinds=[int(x[0]) for x in self.rows]
        require(0<len(held)==v[23]<40 and not BLOCKED.intersection(held) and kinds.count(1)==count
                and kinds.count(2)==kinds.count(4)==kinds.count(6)==1 and kinds.count(3)<=1 and len(kinds)==sum(kinds.count(k) for k in (1,2,3,4,6)),
                'Unverified elite reward shape')
        self.bundle,self.memory,self.active=None,set(),True
        self._publish()

    def _publish(self):
        super()._publish()
        if self.bundle is None and SOZU in dict(game.relics(self.p.base)):
            for a,(kind,j) in self.choices.items():
                if kind=='potion':
                    self.choices[a]=('dismiss',j)
                    self._actions[a]=('dismiss',81+j)

    def step(self,a,*,token):
        if self.choices.get(a,(None,None))[0]=='dismiss':
            require(self.active and self.token==token and self.p==self.provider.peek(),'Expired Sozu click')
            self.active=False;before=self.p;_,idx=self.choices[a];remain=self.rows.copy();remain.pop(idx)
            self.p=self.provider.step(81+idx);self.rows=self._read()
            require(self.p.step_count==before.step_count+1 and self.p.base[:322]==before.base[:322]
                    and self.p.base[706:]==before.base[706:] and self.rows==remain,'Sozu changed other assets')
            self.active=True;self._publish();return self.view
        if a!=self.relic_control:return super().step(a,token=token)
        require(self.active and self.token==token and self.p==self.provider.peek(),'Expired elite relic choice')
        self.active=False;prev=self.p;v=prev.base;_,idx=self.choices[a];rid=int(self.rows[idx][1])
        remain=self.rows.copy();remain.pop(idx)
        self.p=self.provider.step(81+idx);w=self.p.base;self.rows=self._read()
        want=list(v[:112]);j=32+2*int(v[23]);want[23]+=1;want[j:j+2]=[rid,COUNTERS[rid]]
        require(self.p.step_count==prev.step_count+1 and list(w[:112])==want and game.deck(w)==game.deck(v)
                and self.rows==upgraded_rows(remain,{rid}),'Changed an unrelated card, item, relic or counter')
        self.active=True;self._publish();return self.view

class EliteMixin:
    def _capture(self,source):
        before=self._prior;f=super()._capture(source)
        if not before or f.page!='REWARD_UNVERIFIED' or self._reward is not None or before.engine_steps+1!=source.engine_steps:return f
        v,w=before.state.vector,source.state.vector
        if (v[5:10]!=(20,9,1,4,0) or w[5:10]!=(20,2,0,4,0) or w[0]<=0 or v[3:6]!=w[3:6]
                or game.deck(v)!=game.deck(w) or [k for k,n in game.relics(v)]!=[k for k,n in game.relics(w)]):return f
        try:self._reward=Elite(self._provider,self._delegate)
        except Unsupported:return f
        return super()._capture(source)

def project(f,engine):
    if f.page not in ('COMBAT_REWARD','CARD_REWARD') or set(f.action_gaps)-{'native_reward_legal_oracle_partial'}:return f
    owner=engine._inner.delegate._reward
    if not isinstance(owner,Elite) or not owner.active or owner.p.step_count!=f.engine_steps:return f
    view=owner.frame().policy
    if view.unknown_actions or {a for a,k in enumerate(f.supported_actions) if k}!=set(owner._actions):return f
    return replace(f,policy_mask=f.supported_actions,action_gaps=())
