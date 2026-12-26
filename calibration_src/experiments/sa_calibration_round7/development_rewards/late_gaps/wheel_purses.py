"""Several simultaneous loot modifiers on a single ordinary battle: purses, card groups and Sozu."""
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from experiments.reward_ui_adapter.adapter import Unsupported,require
from ...deep_state.box_rewards import session as box
from ...elite_claims import session as elites
from ...special_loot import session as cards
from ...linked_loot.purse import LooterLoot,Amounts
from ..encounters import session as room
from ...advanced_choices import rewards as menus

def eligible(v):
    ids=room.game.relics(v);hold=set(dict(ids))
    return (0<len(hold)==len(ids)<40 and hold<=room.prev.KNOWN|{box.BOX,room.SOZU,room.DARK,room.ABACUS}
            and not hold&(room.prev.SCOPE_EXCEPTIONS-{room.SOZU,cards.WHEEL}))
owed=_local_dependencies(room.prev.money.earned,held=eligible)

class Physical(LooterLoot):
    _read=room.Room._read
    def __init__(self,provider,core,amount,escaped):
        self.provider,self.core,self.p=provider,core,provider.peek()
        self.rows=self._read();v=self.p.base;held=dict(room.game.relics(v));self.double=bool(amount)
        cash=[r[1] for r in self.rows if r[0]==4]
        require(cash==[r[1] for r in self.rows[:len(cash)]] and len(cash)==int(not escaped)+int(self.double)
                and (not amount or cash[0]==amount),'Ordinary and stolen gold are not correctly bound')
        self.amounts=Amounts(provider,amount,cash[1]) if self.double else SimpleNamespace(gold=[(n,0) for n in cash])
        groups=2 if cards.WHEEL in held else 1
        width=max(1,3+int(room.prev.Q in held)-2*int(room.prev.combat.BUSTED in held))
        require(cards.card_groups(self.rows)==list(range(groups)) and all(sum(x[0]==1 and x[3]==g for x in self.rows)==width for g in range(groups))
                and all(x[0] in (1,3,4,6) for x in self.rows),'Wrong natural card groups or items')
        for j,x in enumerate(self.rows):
            if x[0] not in (1,3,4) or (self.double and x[0]==4):continue
            env=provider.backend._env.clone()
            if x[0]==3 and not x[5]:
                require(not env.is_valid(81+j) and all(v[17:17+int(v[16])]),'Potion disabled with empty slot')
                continue
            require(env.is_valid(81+j) and env.step(81+j),'Source reward was not executable')
            expected=list(v[:112]);d=room.game.deck(v)
            if x[0]==4:expected[2]+=x[1]
            if x[0]==1:expected[22]+=1;d+=((x[1],x[2]),)
            if x[0]==3 and room.SOZU not in held:
                k=next(i for i in range(int(v[16])) if not v[17+i]);expected[17+k]=x[1]
            w=tuple(env.observe());require(w[:112]==tuple(expected) and room.game.deck(w)==d,'Loot modifiers changed other assets')
        self.bundle,self.memory,self.active=None,set(),True;self._publish()
    def _publish(self):
        super()._publish()
        if room.SOZU in dict(room.game.relics(self.p.base)):
            for a,(op,j) in self.choices.items():
                if op=='potion':self.choices[a]=('dismiss',j);self._actions[a]=('dismiss',81+j)
    def step(self,a,*,token):
        op=self.choices.get(a,(None,))[0]
        if op=='dismiss':return elites.Elite.step(self,a,token=token)
        if op=='gold' and not self.double:
            old=self.amounts.gold;self.amounts.gold=[]
            try:return cards.SpecialLoot.step(self,a,token=token)
            except Exception:
                self.amounts.gold=old
                raise
        return super().step(a,token=token)

def install(engine):
    owner=engine._inner.delegate;previous=owner._capture
    def capture(source):
        before=owner._prior;watch=getattr(owner,'_last_fight_purses',None)
        f=previous(source);w=source.state.vector
        if (not before or before.engine_steps+1!=source.engine_steps or f.page!='REWARD_UNVERIFIED' or owner._reward is not None
                or w[6:10]!=(2,0,5,0) or before.state.vector[6:10]!=(9,1,5,0) or not w[0] or not eligible(w)):return f
        v=before.state.vector
        if v[3:6]!=w[3:6] or room.game.deck(v)!=room.game.deck(w) or list(dict(room.game.relics(v)))!=list(dict(room.game.relics(w))):return f
        env=owner._provider.backend._env;actors=room.enemy_receipt(env,source.engine_steps)
        if not actors:return f
        n=owed(before,source,watch,env)
        if any(m['id'] in ('LOOTER','MUGGER') for m in actors) and n is None:return f
        try:reward=Physical(owner._provider,owner._delegate,n,all(m['escaping'] for m in actors))
        except Unsupported:return f
        owner._reward=reward
        return previous(source)
    owner._capture=capture;return engine
project=_local_dependencies(menus.project,SOURCES=menus.SOURCES+(Physical,))
