"""Identify separate physical card bundles and the optional max-health award on original reward pages."""
from uuid import uuid4
from experiments.reward_ui_adapter.adapter import Frame,RewardView,Exit,Unsupported,require
from ..combat_rewards.ambush import OUTSIDE
from ..combat_rewards.session import ended,inventory
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from ..event_results import session as events

WHEEL,BOWL,EGG,RING=[events.relic_id(k) for k in ('PRAYER_WHEEL','SINGING_BOWL','TOXIC_EGG','RING_OF_THE_SNAKE')]
EGG_PARTY={EGG,events.relic_id('STRAWBERRY'),events.relic_id('CALLING_BELL')}
ending=_local_dependencies(ended,inventory=lambda v:bool(set(dict(events.relics(v))) in ({RING,WHEEL},{RING,BOWL},EGG_PARTY)))


def rows_for(packet,provider,rooms=(5,)):
    b=packet.base;r=provider.backend._current
    require(not packet.event and packet.step_count==r.engine_steps and r.raw_base==b and b[5:8]==(20,2,0) and b[8] in rooms and not b[9]
            and r.packet_sha256==r.choice_metadata['packet_sha256'] and len(r.packet_sha256)==64,'Missing ordinary reward binding')
    options=[]
    for i,d in enumerate(r.choice_metadata['choices']):
        start=322+6*i;x=b[start:start+6];ref=d['source_ref']
        require(d['described'] and d['slot']==ref['public_slot']==i and ref['container']=='displayed_reward_actions'
                and ref['base_offset']==start and d['sim_action']==81+i and d['parameters']==x[1:5] and d['kind']==x[0]
                and packet.mask146[81+i]==d['legal']==x[5] and x[4]==0,'Reward coordinates changed')
        require(d['kind_name']=={1:'CARD',3:'POTION',4:'GOLD',6:'SKIP',14:'SINGING_BOWL'}.get(x[0])
                and x[3] in (0,1) and (x[0] in (1,14) or x[3]==0)
                and (x[0]==3 or x[5]) and (x[0] in (1,) or not x[2]),'Unknown special reward')
        if x[0]==1:
            index=int(x[1])-1;c=d['card_identity']
            require(c['observation_id']==x[1] and c['enum_id']==index and c['native_id']==provider.backend._backend.CARD_IDS[index]
                    and x[2] in (0,1),'Unidentified special reward card')
            if EGG in dict(events.relics(b)) and events.TYPES[str(index)]=='SKILL':
                require(x[2]==1,'Toxic Egg failed to upgrade a displayed skill')
        options.append(x)
    require(len(options)<=12 and not any(b[322+len(options)*6:706]) and not any(packet.mask146[81+len(options):]),'Reward list overflows')
    require(sum(x[0]==6 for x in options)==1 and all(sum(x[0]==kind for x in options)<=1 for kind in (3,4)), 'Duplicate gold, potion or exit')
    return options


def card_groups(rows):
    return sorted({int(x[3]) for x in rows if x[0]==1})


class SpecialLoot:
    def __init__(self,provider,core):
        self.provider=provider;self.core=core;self.p=provider.peek();self.rows=rows_for(self.p,provider)
        self.bundle=None;self.memory=set();self.active=True
        held=set(dict(events.relics(self.p.base)))
        n=2 if WHEEL in held else 1
        groups=card_groups(self.rows)
        require(groups==list(range(n)) and all(sum(x[0]==1 and x[3]==g for x in self.rows)==3 for g in groups)
                and [x[3] for x in self.rows if x[0]==14]==(groups if BOWL in held else []),'Reward identity does not match carried relics')
        self._publish()

    def _read(self):
        return rows_for(self.p,self.provider)

    def _publish(self):
        b=list(self.p.base);b[322:706]=[0]*384
        self._actions={};unknown=[]
        source={(m.policy_id,m.simulator_id) for m in self.core._current.action_bindings}
        capacity=int(b[16]);full=all(b[17:17+capacity])
        for i in range(capacity):
            if not b[17+i]:continue
            if (105+i,75+i) in source and self.p.mask146[75+i]:self._actions[105+i]=('discard',i)
            else:unknown.append(105+i)
            if b[17+i] in OUTSIDE:unknown.append(70+i)
        def option(i,row,kind,idx):
            b[322+6*i:328+6*i]=[*row[:5],1]
            self._actions[110+i]=(kind,idx)
        if self.bundle is not None:
            b[6]=10;i=0
            for typ in (1,14):
                for j,x in enumerate(self.rows):
                    if x[0]==typ and x[3]==self.bundle:
                        option(i,x,'card' if typ==1 else 'bowl',j);i+=1
            self._actions[177]=('back',None)
        else:
            i=0
            for typ in (4,3):
                for j,x in enumerate(self.rows):
                    if x[0]==typ:
                        if typ==3:require(bool(x[5])!=full,'Potion reward capacity does not match row')
                        option(i,x,'gold' if typ==4 else 'full' if full else 'potion',j);i+=1
            for g in card_groups(self.rows):
                option(i,(15,0,0,g,0,1),'open',g);i+=1
            for x in self.rows:
                if x[0]==1 and x[3] in self.memory:
                    b[322+6*i:328+6*i]=[*x[:4],1,0];i+=1
            self._actions[171]=('proceed',next(j for j,r in enumerate(self.rows) if r[0]==6))
        self.choices=dict(self._actions)
        self._actions={a:(op,None if op in ('open','back','full') else 75+j if op=='discard' else 81+j) for a,(op,j) in self.choices.items()}
        self.token=uuid4().hex
        self.view=Frame(self.token,RewardView(tuple(b),tuple(i in self._actions for i in range(189)),
                                              'COMBAT_REWARD' if self.bundle is None else 'CARD_REWARD',tuple(unknown)))

    def frame(self):
        require(self.active,'Expired special reward page')
        return self.view

    def step(self,aid,*,token):
        require(self.active and self.token==token and self.provider.peek()==self.p and aid in self._actions,'Expired special reward action')
        op,j=self.choices[aid]
        if op in ('open','back','full'):
            if op=='open':self.bundle=j;self.memory.add(j)
            if op=='back':self.bundle=None
            self._publish()
            return self.view
        before=self.p;v=before.base;self.active=False
        if op=='discard':
            src=self.core._current
            self.core.step(aid,frame_id=src.frame_id,action_version=src.action_version)
            self.p=self.provider.peek()
        else:self.p=self.provider.step(81+j)
        w=self.p.base
        require(self.p.step_count==before.step_count+1,'Special reward action did not advance once')
        expected=list(v[:112]);cards=events.deck(v)
        remaining=self.rows.copy()
        if op=='discard':expected[17+j]=0
        elif op in ('bowl','card'):
            x=self.rows[j];g=int(x[3])
            require(g==self.bundle,'Claimed a card from a different bundle')
            if op=='bowl':expected[0]+=2;expected[1]+=2
            else:
                expected[22]+=1;cards+=((int(x[1]),int(x[2])),)
            remaining=[r for r in remaining if not (r[0] in (1,14) and r[3]==g)]
            remaining=[(*r[:3],r[3]-int(r[0] in (1,14) and r[3]>g),*r[4:]) for r in remaining]
            self.bundle=None
            self.memory={i-int(i>g) for i in self.memory if i!=g}
        elif op=='gold':expected[2]+=self.rows[j][1];remaining.pop(j)
        elif op=='potion':
            slot=next(i for i in range(int(v[16])) if not v[17+i])
            expected[17+slot]=self.rows[j][1];remaining.pop(j)
        elif op=='proceed':expected[6]=5
        require(expected[:10]==list(w[:10]) and expected[12:15]==list(w[12:15]) and expected[16:24]==list(w[16:24])
                and expected[32:112]==list(w[32:112]) and cards==events.deck(w),'Reward settlement changed the wrong assets')
        if op=='proceed':return Exit()
        self.rows=self._read()
        require([r[:5] for r in self.rows]==[r[:5] for r in remaining],'Unclaimed bundles changed identity or order')
        self.active=True;self._publish();return self.view


class SpecialLootMixin:
    def _capture(self,source):
        prior=self._prior
        out=super()._capture(source)
        if out.page!='REWARD_UNVERIFIED' or self._reward is not None or not ending(prior,source):return out
        try:self._reward=SpecialLoot(self._provider,self._delegate)
        except Unsupported:return out
        return super()._capture(source)
