"""An extra Matryoshka relic remains independent of the sapphire-linked chest relic."""
from dataclasses import replace
from uuid import uuid4
from experiments.reward_ui_adapter.adapter import Unsupported,require,Frame,RewardView,Exit
from ...treasure_claims import session as base
from ...advanced_choices import rewards as earlier
from ...event_results import session as game
from ...shop_range.followup import effects as fx
from ..session import counter

DOLL,WHET,PEAR=(game.relic_id(k) for k in ('MATRYOSHKA','WHETSTONE','PEAR'))
def whet(v,state):
    seq=fx.Sequence(state)
    rnd=(seq.next()^fx.MULT)&fx.JAVA_MASK
    deck=list(game.deck(v));positions=[i for i,(c,n) in enumerate(deck) if not n and game.TYPES[str(c-1)]=='ATTACK']
    for size in range(len(positions),1,-1):
        while True:
            rnd=(rnd*fx.MULT+11)&fx.JAVA_MASK;bits=rnd>>17
            if not size&(size-1):j=size*bits>>31;break
            j=bits%size
            if bits-j+size-1<1<<31:break
        positions[size-1],positions[j]=positions[j],positions[size-1]
    for j in positions[:2]:deck[j]=deck[j][0],1
    return tuple(deck),seq.state()

def receipt(v,w,kind,item,rng,end):
    if kind!='relic':return base.receipt(v,w,kind,item,rng,end)
    if item==earlier.COIN:return earlier.coin_or_original(v,w,kind,item,rng,end)
    n=int(v[23]);held=dict(game.relics(v))
    if not 0<n<40 or item in held or item not in set(counter)|set(game.DIRECT_HP)|{WHET}:return False
    increase=game.DIRECT_HP.get(item,0)
    deck,rng=whet(v,rng) if item==WHET else (game.deck(v),rng)
    return (w[:6]==(v[0]+increase,v[1]+increase,*v[2:6]) and w[10:23]==v[10:23] and w[23]==n+1 and w[24:26]==v[24:26]
            and game.relics(w)==game.relics(v)+((item,counter.get(item,0)),) and game.deck(w)==deck and end==rng)

def physical(provider,p):
    v=p.base;raw=provider.backend._current
    require(raw.engine_steps==p.step_count and raw.raw_base==v and not p.event and v[5:10]==(20,2,0,6,0)
            and len(raw.packet_sha256)==64 and raw.packet_sha256==raw.choice_metadata['packet_sha256'],'Wrong chest snapshot')
    rows=[]
    for j,d in enumerate(raw.choice_metadata['choices']):
        k=322+6*j;x=v[k:k+6];kind,val=map(int,x[:2]);ref=d['source_ref']
        require(d['slot']==ref['public_slot']==j and ref['base_offset']==k and ref['container']=='displayed_reward_actions'
                and d['sim_action']==81+j and d['described'] and d['legal']==p.mask146[81+j]==x[5]==1
                and d['parameters']==x[1:5] and d['kind']==kind and d['kind_name']==base.KIND.get(kind)
                and x[2:5]==(0,0,0) and (kind!=5 or val==2) and (kind!=4 or val>0) and (kind!=6 or not val),'Unbound treasure item')
        rows.append((kind,val))
    ks=[k for k,i in rows]
    require(ks==sorted(ks,key=(4,2,5,6).index) and ks.count(2)<=2 and ks.count(4)<=1 and ks.count(5)<=1 and ks.count(6)==1
            and len(set(rows))==len(rows) and not any(p.mask146[81+len(rows):]) and not any(v[322+6*len(rows):706]),'Unknown chest layout')
    return rows

class Chest(base.Treasure):
    def __init__(self,provider,core,extra):
        self.provider,self.core,self.p=provider,core,provider.peek();self.rows=physical(provider,self.p)
        drops=[n for k,n in self.rows if k==2]
        require(len(drops)==1+extra and (any(k==5 for k,n in self.rows)==(self.p.base[14]==0)),'Wrong number of separate relics')
        self.linked=drops[-1];self.active=True;self._publish()
    def _publish(self):
        b=list(self.p.base);b[322:706]=[0]*384;self._actions={};unknown=[];env=self.provider.backend._env
        rng=fx.reader().streams(env)[1]
        for i,(kind,val) in enumerate(self.rows):
            a=171 if kind==6 else 110+i
            if a!=171:b[322+6*i:328+6*i]=[kind,val,self.linked if kind==5 else 0,0,0,1]
            op={2:'relic',4:'gold',5:'key',6:'leave'}[kind]
            trial=env.clone();eid=81+i
            if trial.is_valid(eid) and trial.step(eid) and receipt(self.p.base,tuple(trial.observe()),op,val,rng,fx.reader().streams(trial)[1]):
                self._actions[a]=(op,eid)
            else:unknown.append(a)
        for j,potion in enumerate(b[17:17+int(b[16])]):
            if not potion:continue
            if any((m.policy_id,m.simulator_id)==(105+j,75+j) for m in self.core._current.action_bindings):self._actions[105+j]=('discard',75+j)
            else:unknown.append(105+j)
            if potion in base.belt.OUTSIDE:unknown.append(70+j)
        self.token=uuid4().hex
        self.view=Frame(self.token,RewardView(tuple(b),tuple(a in self._actions for a in range(189)),'COMBAT_REWARD',tuple(unknown)))
    def step(self,a,*,token):
        require(self.active and token==self.token and a in self._actions and self.p==self.provider.peek(),'Stale treasure action')
        self.active=False
        env=self.provider.backend._env;rng=fx.reader().streams(env)[1]
        before=self.p;op,eid=self._actions[a];remaining=self.rows.copy()
        if op=='discard':
            src=self.core._current;val=a-105;self.core.step(a,frame_id=src.frame_id,action_version=src.action_version);self.p=self.provider.peek()
        else:
            kind,val=self.rows[eid-81]
            self.p=self.provider.step(eid)
            if op in ('key','relic') and (kind==5 or val==self.linked):
                remaining=[r for r in remaining if r not in ((5,2),(2,self.linked))]
            elif op!='leave':remaining.pop(eid-81)
        require(self.p.step_count==before.step_count+1 and receipt(before.base,self.p.base,op,val,rng,fx.reader().streams(env)[1]),'Wrong chest settlement')
        if op=='leave':require(self.p.base[6]==5,'Chest did not return to map');return Exit()
        self.rows=physical(self.provider,self.p)
        require(self.rows==remaining,'Independent and linked chest relics were confused')
        self.active=True;self._publish();return self.view

def opened(before,source):
    if base.opened(before,source):return 0
    if not before:return None
    v,w=before.state.vector,source.state.vector
    if v[5:10]!=(20,6,0,6,0) or w[5:10]!=(20,2,0,6,0):return None
    old=dict(game.relics(v)).get(DOLL,0);new=dict(game.relics(w)).get(DOLL,0)
    if old<=1 or old-new!=1:return None
    current=list(v);idx=next(j for j in range(32,112,2) if v[j]==DOLL)
    current[idx+1]=new
    return 1 if base.opened(replace(before,state=replace(before.state,vector=tuple(current))),source) else None

def install(engine):
    owner=engine._inner.delegate;previous=owner._capture
    def capture(source):
        before=owner._prior;f=previous(source)
        if f.page!='REWARD_UNVERIFIED' or owner._reward is not None:return f
        extra=opened(before,source)
        if extra is None:return f
        try:reward=Chest(owner._provider,owner._delegate,extra)
        except Unsupported:return f
        owner._reward=reward
        return previous(source)
    owner._capture=capture;return engine
