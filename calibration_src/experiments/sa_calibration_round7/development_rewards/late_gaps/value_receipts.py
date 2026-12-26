"""Bind ordinary/elite loot by checking every offer against retail pickup rules and the actual carried inventory."""
from dataclasses import replace
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory
from ...death_family.thief_rewards.observation.build import build
from experiments.reward_ui_adapter.adapter import Frame,Unsupported,require
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from ...special_loot import session as cards
from ...elite_loot import session as base
from ...elite_claims import session as elites
from ...linked_loot.purse import Amounts
from ...event_results import session as game
from ..session import counter,BlockedAmounts
from ..encounters import session as room

CERAMIC=room.prev.combat.CERAMIC
earned=_local_dependencies(room.prev.money.earned,held=lambda v:0<v[23]<40)

@lru_cache(maxsize=1)
def settled_purses():
    with TemporaryDirectory() as folder:
        return build(folder,Path(__file__).with_name('purse_finish.cpp'),'_r7_last_purse')


def last_turn_cash(prior,source,watch,env,actors):
    previous=earned(prior,source,watch,env)
    if previous is None:return None
    native,rows=settled_purses().read(env,source.engine_steps)
    ids,old=watch[2:]
    if tuple(x[0] for x in rows)!=tuple(ids):return None
    delta=[new[1]-n for new,n in zip(rows,old,strict=True)]
    if any(n<0 for n in delta):return None
    # A thief may complete its own final attack and then die to thorns in that tick.
    before,after=prior.state.vector,source.state.vector
    if sum(delta)!=before[2]-after[2]:return None
    killed=sum(r[1] for r,m in zip(rows,actors,strict=True) if not m['escaping'] and m['hp']==0)
    return killed if killed==native else None

def assets(v,r):
    """One original unmodified claim: special acquisition effects must match before publishing."""
    typ,item,level=map(int,r[:3]);held=dict(game.relics(v));w=list(v[:112]);deck=game.deck(v)
    if typ==4:
        if room.ECTO not in held:w[2]+=item
    elif typ==1:
        w[22]+=1;deck+=((item,level),)
        if CERAMIC in held and room.ECTO not in held:w[2]+=9
    elif typ==2:
        require(item in counter and item not in held and 0<v[23]<40,'Unknown elite pickup effect or full inventory')
        i=32+int(v[23])*2;w[i:i+2]=[item,counter[item]];w[23]+=1
    elif typ==3 and room.SOZU not in held:
        slot=next((j for j in range(int(v[16])) if not v[17+j]),None)
        require(slot is not None,'Unexpected accepted potion')
        w[17+slot]=item
    return tuple(w),deck

class Checked(elites.Elite):
    def __init__(self,provider,core,owed,escaped):
        self.provider,self.core,self.p=provider,core,provider.peek()
        v=self.p.base;self.rows=self._read();held=dict(game.relics(v));kinds=[r[0] for r in self.rows]
        width=max(1,3+(room.prev.Q in held)-2*(room.prev.combat.BUSTED in held))
        groups=2 if v[8]==5 and cards.WHEEL in held else 1
        require(cards.card_groups(self.rows)==list(range(groups)) and all(sum(r[0]==1 and r[3]==g for r in self.rows)==width for g in range(groups))
                and kinds.count(2)==int(v[8]==4) and kinds.count(4)==int(not escaped)+int(bool(owed))
                and not ({room.menus.IDOL,cards.BOWL}&set(held)),'Unbound optional reward modifiers')
        self.cash=None
        if owed:
            require(kinds[:2]==[4,4] and self.rows[0][1]==owed,'Wrong recovered gold')
            self.cash=(BlockedAmounts if room.ECTO in held else Amounts)(provider,owed,self.rows[1][1])
        self.bundle,self.memory,self.active=None,set(),True
        self._audit()
        self._publish()
    def _read(self):
        return room.physical(self.provider,self.p)
    def _audit(self):
        v=self.p.base;env=self.provider.backend._env
        for j,r in enumerate(self.rows):
            if r[0]==6 or (r[0]==4 and self.cash is not None):continue
            if not r[5]:
                require(r[0]==3 and not env.is_valid(81+j) and all(v[17:17+int(v[16])]),'Disabled reward is not backed by a full belt')
                continue
            wanted,deck=assets(v,r);trial=env.clone()
            require(trial.is_valid(81+j) and trial.step(81+j) and trial.steps==env.steps+1,'Unbound physical loot')
            w=tuple(trial.observe())
            require(w[:112]==wanted and game.deck(w)==deck,'Specific item has another settlement')
    def _publish(self):
        super()._publish()
        if self.cash is None or self.bundle is not None:return
        v=list(self.view.policy.base1761)
        for i,(amount,tag) in enumerate(self.cash.gold):
            j=322+6*i;require(v[j:j+3]==[4,amount,0],'Wrong displayed purse');v[j+2]=tag
        self.view=Frame(self.token,replace(self.view.policy,base1761=tuple(v)))
    def step(self,a,*,token):
        require(self.active and token==self.token and self.p==self.provider.peek() and a in self.choices,'Expired physical claim')
        op,j=self.choices[a]
        if op in ('open','back','full','discard','proceed'):return cards.SpecialLoot.step(self,a,token=token)
        self.active=False;before=self.p;v=before.base;r=self.rows[j];want,deck=assets(v,r);remaining=self.rows.copy()
        if op=='gold' and self.cash is not None:
            self.cash.claim(j,self.core);self.p=self.provider.peek()
        else:self.p=self.provider.step(81+j)
        if r[0]==1:
            g=int(r[3]);require(g==self.bundle,'Picked from another group')
            remaining=[tuple([*x[:3],x[3]-int(x[0]==1 and x[3]>g),*x[4:]]) for x in remaining if not (x[0]==1 and x[3]==g)]
            self.memory={k-int(k>g) for k in self.memory if k!=g};self.bundle=None
        else:remaining.pop(j)
        self.rows=self._read()
        require(self.p.step_count==before.step_count+1 and want==self.p.base[:112] and game.deck(self.p.base)==deck
                and [r[:5] for r in self.rows]==[r[:5] for r in remaining],'Incorrect acquired item or remaining list')
        self.active=True;self._publish();return self.view

def install(engine):
    owner=engine._inner.delegate;old=owner._capture
    def capture(source):
        prior=owner._prior;watch=getattr(owner,'_last_fight_purses',None)
        f=old(source);w=source.state.vector
        if (not prior or prior.engine_steps+1!=source.engine_steps or owner._reward is not None or f.page!='REWARD_UNVERIFIED'
                or source.done or not w[0] or w[8] not in (4,5) or w[6:8]!=(2,0)):return f
        v=prior.state.vector
        if (v[6:10]!=(9,1,w[8],0) or v[3:6]!=w[3:6] or game.deck(v)!=game.deck(w)
                or list(dict(game.relics(v)))!=list(dict(game.relics(w)))):return f
        env=owner._provider.backend._env;actors=room.enemy_receipt(env,source.engine_steps)
        if not actors:return f
        amount=None
        if any(m['id'] in ('LOOTER','MUGGER') for m in actors):
            amount=last_turn_cash(prior,source,watch,env,actors)
            if amount is None:return f
        try:owner._reward=Checked(owner._provider,owner._delegate,amount,all(m['escaping'] for m in actors))
        except Unsupported:return f
        return old(source)
    owner._capture=capture;return engine

project=elites.project
