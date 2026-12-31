"""Bind an elite's immediate reward modifiers to the remaining physical cards and optional key."""
from ...reward_carry.emerald import Emerald
from ...elite_claims import session as elite
from ...development_rewards.late_gaps.value_receipts import Checked
from ..discovery_mechanics.elite_bowl import Bowl,BOWL
from experiments.reward_ui_adapter.adapter import require
from ...event_results.session import relic_id,deck,relics

EGGS={relic_id('TOXIC_EGG'),relic_id('MOLTEN_EGG')}
PARTIES={frozenset(relic_id(r) for r in party) for party in (
    ('TINY_HOUSE',),('RUNIC_PYRAMID',),('PHILOSOPHERS_STONE','BRONZE_SCALES','QUESTION_CARD'),
    ('CURSED_KEY','NLOTHS_HUNGRY_FACE'),('RING_OF_THE_SNAKE','NEOWS_LAMENT'))}

class Egg(Emerald):
    def step(self,action,*,token):
        op,index=self.choices.get(action,(None,None))
        if op!='relic':return super().step(action,token=token)
        before=self.p; item=int(self.rows[index][1])
        require(self.active and token==self.token and self.p==self.provider.peek() and item in EGGS,'Expired egg reward')
        remaining=[r for k,r in enumerate(self.rows) if k!=index]
        want=list(before.base[:112]);i=32+2*int(want[23]);want[23]+=1;want[i:i+2]=[item,0]
        self.active=False;self.p=self.provider.step(81+index)
        self.rows=self._read()
        require(self.p.step_count==before.step_count+1 and list(self.p.base[:112])==want and
                deck(self.p.base)==deck(before.base) and self.rows==elite.upgraded_rows(remaining,{item}),
                'An egg changed resources or rewards beyond the displayed cards of its type')
        self.active=True;self._publish();return self.view

def install(engine):
    holder=engine._inner.delegate;capture=holder._capture
    def receive(source):
        f=capture(source);current=holder._reward
        if f.page!='COMBAT_REWARD' or type(current) not in (elite.Elite,Emerald,Checked):return f
        if not current.active or current.bundle is not None or not current.p==current.provider.peek():return f
        items=[int(r[1]) for r in current.rows if r[0]==2]
        if len(items)!=1 or items[0] not in EGGS|{BOWL} or frozenset(dict(relics(current.p.base))) not in PARTIES:return f
        if current.p.base[5:10]!=(20,2,0,4,0):return f
        cls=Bowl if items[0]==BOWL else Egg
        replacement=object.__new__(cls)
        replacement.__dict__.update(vars(current))
        if replacement._read()!=current.rows:return f
        replacement._publish()
        if (replacement.choices!=current.choices or replacement.frame().policy.base1761!=current.frame().policy.base1761 or
                replacement.frame().policy.mask189!=current.frame().policy.mask189):return f
        holder._reward=replacement
        return capture(source)
    holder._capture=receive
    return engine
