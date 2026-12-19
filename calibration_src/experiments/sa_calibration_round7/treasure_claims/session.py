"""Link the precise treasure relic with its alternative blue key and validate each asset mutation."""
from dataclasses import replace
from uuid import uuid4

from experiments.reward_ui_adapter.adapter import Exit,Frame,RewardView,Unsupported,require
from ..event_results.session import deck,relic_id,relics
from ..shop_range import session as belt
from ..shop_range.followup import effects as fx

PASSIVE={relic_id(k) for k in ('BAG_OF_MARBLES','MOLTEN_EGG','WHITE_BEAST_STATUE','BRONZE_SCALES')}
HP={relic_id('STRAWBERRY'):7,relic_id('MANGO'):14}
TINY=relic_id('TINY_CHEST')
PAYLOAD=PASSIVE|set(HP)|{TINY,fx.PAINT}
KIND={2:'RELIC',4:'GOLD',5:'KEY',6:'SKIP'}


def opened(before,after):
    if not before or before.done or after.done or before.engine_steps+1!=after.engine_steps:return False
    v,w=before.state.vector,after.state.vector
    return (v[3]>0 and v[4] in (1,2,3) and v[5:10]==(20,6,0,6,0) and w[5:10]==(20,2,0,6,0)
            and v[30] in (1,2,3) and w[30]==0 and v[31]==1 and v[14] in (0,1)
            and v[322:334]==(12,0,0,0,0,1,6,0,0,0,0,1) and not any(v[334:706])
            and v[:6]==w[:6] and v[10:30]==w[10:30] and v[31:112]==w[31:112] and deck(v)==deck(w))


def physical(provider,p):
    b=p.base;raw=provider.backend._current;choices=raw.choice_metadata['choices']
    require(raw.raw_base==b and raw.engine_steps==p.step_count and raw.packet_sha256==raw.choice_metadata['packet_sha256']
            and len(raw.packet_sha256)==64 and b[5:10]==(20,2,0,6,0) and not p.event and 1<=b[16]<=5,
            'Treasure action snapshot changed')
    rows=[]
    for i,d in enumerate(choices):
        row=b[322+6*i:328+6*i];kind,value=map(int,row[:2]);ref=d['source_ref']
        require(d['slot']==ref['public_slot']==i and ref['base_offset']==322+6*i and ref['container']=='displayed_reward_actions'
                and d['kind']==kind and d['kind_name']==KIND.get(kind) and d['sim_action']==81+i and d['described']
                and d['legal'] and p.mask146[81+i] and d['parameters']==row[1:5] and row[2:]==(0,0,0,1)
                and (kind!=5 or value==2) and (kind!=4 or value>0) and (kind!=6 or value==0),
                'Unbound physical chest row')
        rows.append((kind,value))
    ks=[k for k,n in rows]
    require(ks[-1:]==[6] and ks==[k for k in (4,2,5,6) if k in ks] and len(set(ks))==len(ks)
            and (5 not in ks or 2 in ks) and ((2 not in ks and 5 not in ks) or (5 in ks)==(b[14]==0))
            and not any(b[322+6*len(rows):706]) and not any(p.mask146[81+len(rows):]),'Changed sapphire link')
    return rows


def receipt(v,w,op,value,rng,next_rng):
    expected=list(v[:112]);cards=deck(v)
    if op=='relic':
        pos=32+2*int(v[23])
        if value not in PAYLOAD or value in dict(relics(v)) or pos+1>=112:return False
        expected[pos:pos+2]=[value,1 if value==TINY else 0];expected[23]+=1
        if value in HP:
            expected[0]+=HP[value];expected[1]+=HP[value]
        if value==fx.PAINT:cards,rng=fx.paint(v,rng)
    elif op=='key':expected[14]=1
    elif op=='gold':expected[2]+=value
    elif op=='discard':expected[17+value]=0
    return (w[:6]==tuple(expected[:6]) and w[10:26]==tuple(expected[10:26]) and w[32:112]==tuple(expected[32:112])
            and deck(w)==cards and rng==next_rng)


class Treasure:
    def __init__(self,provider,core):
        self.provider,self.core=provider,core;self.p=provider.peek();self.rows=physical(provider,self.p)
        self.active=True
        require(sum(k==2 for k,n in self.rows)==1 and any(k==2 and n in PAYLOAD for k,n in self.rows),'Unverified drop')
        self._publish()

    def _publish(self):
        b=list(self.p.base);b[322:706]=[0]*384;self._actions={};unknown=[]
        relic=next((n for k,n in self.rows if k==2),0);env=self.provider.backend._env
        initial=fx.reader().streams(env)[1]
        for i,(kind,value) in enumerate(self.rows):
            aid=171 if kind==6 else 110+i;op={2:'relic',4:'gold',5:'key',6:'leave'}[kind]
            if kind!=6:b[322+6*i:328+6*i]=[kind,value,relic if kind==5 else 0,0,0,1]
            test=env.clone();eid=81+i
            if test.is_valid(eid) and test.step(eid) and receipt(self.p.base,tuple(test.observe()),op,value,initial,fx.reader().streams(test)[1]):
                self._actions[aid]=(op,eid)
            else:unknown.append(aid)
        for i,item in enumerate(b[17:17+int(b[16])]):
            if not item:continue
            if any((m.policy_id,m.simulator_id)==(105+i,75+i) for m in self.core._current.action_bindings):
                self._actions[105+i]=('discard',75+i)
            else:unknown.append(105+i)
            if item in belt.OUTSIDE:unknown.append(70+i)
        self.token=uuid4().hex
        self.view=Frame(self.token,RewardView(tuple(b),tuple(a in self._actions for a in range(189)),'COMBAT_REWARD',tuple(unknown)))

    def frame(self):
        require(self.active,'Consumed chest');return self.view

    def step(self,a,*,token):
        require(self.active and token==self.token and a in self._actions and self.p==self.provider.peek(),'Expired chest request')
        self.active=False;env=self.provider.backend._env;initial=fx.reader().streams(env)[1]
        prev=self.p;op,eid=self._actions[a];remaining=self.rows.copy()
        if op=='discard':
            src=self.core._current;value=a-105;self.core.step(a,frame_id=src.frame_id,action_version=src.action_version)
            self.p=self.provider.peek()
        else:
            kind,value=self.rows[eid-81]
            self.p=self.provider.step(eid)
            if kind==4:remaining.pop(eid-81)
            if kind in (2,5):remaining=[r for r in remaining if r[0] not in (2,5)]
        require(self.p.step_count==prev.step_count+1 and receipt(prev.base,self.p.base,op,value,initial,fx.reader().streams(env)[1]),
                'Physical treasure asset or upgrade mismatch')
        if op=='leave':
            require(self.p.base[6]==5,'Expected the map after declining remaining items');return Exit()
        self.rows=physical(self.provider,self.p);require(self.rows==remaining,'Linked key or independent gold changed')
        self.active=True;self._publish();return self.view


class TreasureMixin:
    def _capture(self,source):
        before=self._prior;f=super()._capture(source)
        if f.page!='REWARD_UNVERIFIED' or self._reward is not None or not opened(before,source):return f
        try:self._reward=Treasure(self._provider,self._delegate)
        except Unsupported:return f
        return super()._capture(source)

def project(f,engine):
    if f.page!='COMBAT_REWARD' or set(f.action_gaps)-{'native_reward_legal_oracle_partial'}:return f
    owner=engine._inner.delegate._reward
    if not isinstance(owner,Treasure) or not owner.active or owner.p.step_count!=f.engine_steps:return f
    view=owner.frame().policy
    if view.unknown_actions or {a for a,k in enumerate(f.supported_actions) if k}!=set(owner._actions):return f
    return replace(f,policy_mask=f.supported_actions,action_gaps=())
