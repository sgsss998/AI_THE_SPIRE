"""Use the real reward owners for Ectoplasm with Singing Bowl and a final Matryoshka charge."""
from dataclasses import replace
from experiments.reward_ui_adapter.adapter import Unsupported,require
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ...special_loot import session as loot
from ...combat_rewards import session as combat
from ...development_rewards.encounters import chests
from ...advanced_choices.rewards import vouchers
from ...event_results.session import deck,relic_id,relics
from ...ordinary_pairs.reward_inventory.session import GAPS
from ...shop_range.audit import POT
from ..elite_modifiers.paired_orders import POTIONS

BOWL_PARTY=frozenset(relic_id(k) for k in ('ECTOPLASM','HORN_CLEAT','SINGING_BOWL'))
CHEST_PARTY=frozenset(relic_id(k) for k in ('RING_OF_THE_SNAKE','TINY_CHEST','MATRYOSHKA','AKABEKO','PEN_NIB','CERAMIC_FISH','MOLTEN_EGG','SLAVERS_COLLAR'))
MEAL,SHURIKEN=(relic_id(k) for k in ('MEAL_TICKET','SHURIKEN'))
FEAR=next(k for k,v in POTIONS.items() if v=='FearPotion')
CHEST_POTIONS={k for k,v in POT.items() if v in ('GAMBLERS_BREW','FLEX_POTION')}
def held(v):return frozenset(k for k,n in relics(v))
def bowl_inventory(v):
    return held(v)==BOWL_PARTY and int(v[16])==2 and all(w in (0,FEAR) for w in v[17:19])
settled=bind(combat.ended,inventory=bowl_inventory)

class BlockedBowl(loot.SpecialLoot):
    def step(self,a,*,token):
        if self.choices.get(a,(None,None))[0]!='gold':return super().step(a,token=token)
        require(self.active and self.token==token and self.provider.peek()==self.p,'Stale blocked purse')
        _,n=self.choices[a];before=self.p;rem=self.rows.copy();purse=rem.pop(n)
        require(bowl_inventory(before.base) and self.rows==self._read() and purse[0]==4 and purse[1]>0,'Changed blocked purse')
        self.active=False;self.p=self.provider.step(81+n);self.rows=self._read()
        require(self.p.step_count==before.step_count+1 and self.rows==rem and before.base[:322]==self.p.base[:322]
                and before.base[706:]==self.p.base[706:],'Blocked purse changed player or another reward')
        self.active=True;self._publish();return self.view


def last_charge(before,after):
    if before is None or held(before.state.vector)!=CHEST_PARTY:return False
    v=before.state.vector;w=after.state.vector
    if dict(relics(v)).get(chests.DOLL)!=2 or dict(relics(w)).get(chests.DOLL)!=0:return False
    old=list(v);i=next(j for j in range(32,112,2) if v[j]==chests.DOLL);old[i+1]=0
    return chests.base.opened(replace(before,state=replace(before.state,vector=tuple(old))),after)


def treasure_receipt(v,w,op,item,rng,end):
    if op!='relic':return chests.base.receipt(v,w,op,item,rng,end)
    if item not in (MEAL,SHURIKEN) or item in dict(relics(v)) or int(v[23])>=40:return False
    return (w[:6]==v[:6] and w[10:23]==v[10:23] and w[23]==v[23]+1 and w[24:26]==v[24:26]
            and relics(w)==relics(v)+((item,0),) and deck(w)==deck(v) and rng==end)

class LastDoll(chests.Chest):
    _publish=bind(chests.Chest._publish,receipt=treasure_receipt)
    step=bind(chests.Chest.step,receipt=treasure_receipt)


def install(engine):
    if getattr(engine,'_blocked_bowl_last_doll',False):return engine
    controller=engine._inner.delegate;previous=controller._capture
    def capture(source):
        old=controller._prior;f=previous(source)
        if f.page!='REWARD_UNVERIFIED' or controller._reward is not None or source.done:return f
        p=controller._provider;core=controller._delegate
        try:
            if settled(old,source):
                new=BlockedBowl(p,core)
                if any(r[0]==3 and r[1]!=FEAR for r in new.rows):return f
            elif last_charge(old,source):
                new=LastDoll(p,core,1)
                if new.rows!=[(2,MEAL),(2,SHURIKEN),(5,2),(6,0)] or set(source.state.vector[17:19])!=CHEST_POTIONS:return f
            else:return f
        except Unsupported:return f
        controller._reward=new
        return previous(source)
    controller._capture=capture
    engine._blocked_bowl_last_doll=True
    return engine


def project(f,e):
    if f.page not in ('COMBAT_REWARD','CARD_REWARD') or not f.action_gaps or set(f.action_gaps)-GAPS:return f
    owner=e._inner.delegate._reward
    if type(owner) not in (BlockedBowl,LastDoll) or not owner.active or owner.p!=owner.provider.peek() or owner.p.step_count!=f.engine_steps:return f
    if owner.frame().policy.unknown_actions:return f
    v=owner.p.base;ids={a for a,on in enumerate(f.supported_actions) if on}
    belt={105+i for i,w in enumerate(v[17:17+int(v[16])]) if w}
    raw=e._raw;low={j for j,on in enumerate(raw.backend_mask) if on}
    physical=set(range(81,81+len(owner.rows)))|{75+a-105 for a in belt}
    if low!=physical:return f
    if {a for a in ids if 70<=a<110}!=belt or ids!=set(owner._actions):return f
    if type(owner) is BlockedBowl:
        if not bowl_inventory(v) or owner._read()!=owner.rows:return f
        visible=vouchers(f,owner)
    else:
        if not held(v).issubset(CHEST_PARTY|{MEAL,SHURIKEN}) or chests.physical(owner.provider,owner.p)!=owner.rows:return f
        visible=[(k,n,owner.linked if k==5 else 0,0,0,1) for k,n in owner.rows if k!=6]
    presented=[f.state.vector[k:k+6] for k in range(322,706,6) if f.state.vector[k] and not f.state.vector[k+4]]
    if visible is None:return f
    buttons={110+i for i in range(len(visible))}|{177 if f.page=='CARD_REWARD' else 171}|belt
    if visible!=presented or buttons!=ids:return f
    return replace(f,action_gaps=(),policy_mask=f.supported_actions)
