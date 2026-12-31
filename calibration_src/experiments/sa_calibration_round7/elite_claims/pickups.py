"""Original charge, HP, second potion slots, random skill upgrades and Ceramic Fish card gold."""
from experiments.reward_ui_adapter.adapter import Unsupported,require
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from ..shop_range.followup import effects
from ..treasure_claims.session import HP
from ..special_loot import session as cards
from . import session as rule

def rid(n):return rule.game.relic_id(n)
PEAR,BELT,DUVU,PAINT,FISH=(rid(k) for k in ('PEAR','POTION_BELT','DU_VU_DOLL','WAR_PAINT','CERAMIC_FISH'))
HEALTH=HP|{PEAR:10}
COUNTS=rule.COUNTERS|{rid('MATRYOSHKA'):3,rid('OMAMORI'):3,PAINT:0,BELT:0,FISH:0,DUVU:0}|{i:0 for i in HEALTH}
CHANGED=set(COUNTS)-set(rule.COUNTERS)
def counter(v,item):
    if item==DUVU:return 1+sum(rule.game.TYPES[str(c-1)]=='CURSE' for c,u in rule.game.deck(v))
    return COUNTS[item]

class Extra(rule.Elite):
    _physical=_local_dependencies(rule.base.EliteLoot._read,DROPS=CHANGED)
    def __init__(self,provider,core):
        self.provider,self.core,self.p=provider,core,provider.peek();self.rows=self._read()
        v=self.p.base;held=dict(rule.game.relics(v));drop=next((int(r[1]) for r in self.rows if r[0]==2),None)
        num=max(1,3+int(rid('QUESTION_CARD') in held)-2*int(rule.BUSTED in held))
        require(len(held)==v[23]<40 and drop in CHANGED and len([x for x in self.rows if x[0]==1])==num
                and len([x for x in self.rows if x[0]==4])==1 and not (set(held)&rule.BLOCKED)
                and not (drop in HEALTH and rid('MARK_OF_THE_BLOOM') in held)
                and not (drop==BELT and v[16]+2>5),'Additional non-ordinary pickup')
        self.bundle,self.memory,self.active=None,set(),True
        self._publish()
    def step(self,a,*,token):
        op,j=self.choices.get(a,(None,None))
        if op=='card' and FISH in dict(rule.game.relics(self.p.base)):
            require(self.active and self.token==token and self.p==self.provider.peek(),'Expired Ceramic card')
            v=self.p.base;before=self.p;target=self.rows[j];remaining=[x for x in self.rows if x[0]!=1]
            require(target[3]==self.bundle,'Changed Ceramic card group')
            self.active=False;self.p=self.provider.step(81+j);w=self.p.base;wish=list(v[:112]);wish[2]+=9;wish[22]+=1
            self.rows=self._read()
            require(self.p.step_count==before.step_count+1 and list(w[:112])==wish and self.rows==remaining
                    and rule.game.deck(w)==rule.game.deck(v)+((int(target[1]),int(target[2])),),'Wrong Ceramic Fish card or gold')
            self.memory=set();self.bundle=None;self.active=True;self._publish();return self.view
        if op!='relic':return super().step(a,token=token)
        require(self.active and self.token==token and self.p==self.provider.peek(),'Stale elite pickup')
        prev=self.p;v=prev.base;remain=self.rows.copy();_,item,*_=remain.pop(j);item=int(item)
        env=self.provider.backend._env;start=effects.reader().streams(env)[1]
        newdeck,post=effects.paint(v,start) if item==PAINT else (rule.game.deck(v),start)
        want=list(v[:112]);i=32+2*int(v[23]);want[23]+=1;want[i:i+2]=[item,counter(v,item)]
        if item in HEALTH:want[0]+=HEALTH[item];want[1]+=HEALTH[item]
        if item==BELT:want[16]+=2
        self.active=False;self.p=self.provider.step(81+j);w=self.p.base;self.rows=self._read()
        require(self.p.step_count==prev.step_count+1 and list(w[:112])==want and rule.game.deck(w)==newdeck
                and effects.reader().streams(env)[1]==post and self.rows==remain,'Wrong elite pickup benefit')
        self.active=True;self._publish();return self.view

class ExtraMixin:
    def _capture(self,source):
        before=self._prior;f=super()._capture(source)
        if not before or f.page!='REWARD_UNVERIFIED' or self._reward is not None or before.engine_steps+1!=source.engine_steps:return f
        v,w=before.state.vector,source.state.vector
        if (v[5:10]!=(20,9,1,4,0) or w[5:10]!=(20,2,0,4,0) or w[0]<=0 or v[3:6]!=w[3:6]
                or rule.game.deck(v)!=rule.game.deck(w) or list(dict(rule.game.relics(v)))!=list(dict(rule.game.relics(w)))):return f
        try:self._reward=Extra(self._provider,self._delegate)
        except Unsupported:return f
        return super()._capture(source)
