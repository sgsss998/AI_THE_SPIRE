"""Physical gold, Odd Mushroom and card bundle after fighting three Fungi Beasts in an event."""
from dataclasses import replace
from uuid import uuid4
from experiments.reward_ui_adapter.adapter import Frame,RewardView,Exit,Unsupported,require
from .ambush import FUNGI,OUTSIDE
from .expanded import ALLOW
from ..event_results import session as events
from ..event_rewards import session as items

MUSHROOM=events.relic_id('ODD_MUSHROOM')


def read_rows(p,provider):
    b=p.base;raw=provider.backend._current
    require(not p.event and b[4:10]==(1,20,2,0,3,0) and raw.raw_base==b and raw.engine_steps==p.step_count
            and len(raw.packet_sha256)==64 and raw.packet_sha256==raw.choice_metadata['packet_sha256'],'Wrong mushrooms reward packet')
    rows=[]
    for j,row in enumerate(raw.choice_metadata['choices']):
        i=322+6*j;r=tuple(b[i:i+6]);ref=row['source_ref']
        require(row['slot']==ref['public_slot']==j and ref['base_offset']==i and ref['container']=='displayed_reward_actions'
                and row['sim_action']==81+j and row['kind']==r[0] and row['parameters']==r[1:5]
                and row['legal']==p.mask146[81+j]==r[5]==1 and row['described'] and r[3:5]==(0,0),'Mushroom reward origin lost')
        if r[0]==1:
            card=row['card_identity']; require(card['observation_id']==r[1] and card['native_id']==provider.backend._backend.CARD_IDS[int(r[1])-1],
                                              'Unbound mushroom fight card')
        rows.append(r)
    require(len(rows)<=7 and not any(b[322+6*len(rows):706]) and rows[-1]==(6,0,0,0,0,1),'Unrecognized mushroom reward extent')
    kinds=[r[0] for r in rows]
    require(kinds.count(1) in (0,3) and kinds.count(2)<=1 and kinds.count(4)<=1 and kinds.count(6)==1 and
            set(kinds)<={1,2,4,6} and all(r[1]==MUSHROOM for r in rows if r[0]==2),'Unexpected mushroom fight reward')
    return rows


class MushroomReward:
    def __init__(self,p,core):
        self.provider=p;self.core=core;self.packet=p.peek();self.rows=read_rows(self.packet,p)
        require(sorted(r[0] for r in self.rows)==[1,1,1,2,4,6],'Expected a full mushroom encounter reward')
        self.open=False;self.known=False;self.active=True;self._publish()

    def _publish(self):
        b=list(self.packet.base);b[322:706]=[0]*384
        self._actions={};unknown=[]
        self.token=uuid4().hex
        src=self.core._current
        bindings={(x.policy_id,x.simulator_id) for x in src.action_bindings}
        for j in range(int(b[16])):
            if b[17+j] and (105+j,75+j) in bindings and self.packet.mask146[75+j]:self._actions[105+j]=('discard',75+j)
            if b[17+j] in OUTSIDE:unknown.append(70+j)
            if b[17+j] and 105+j not in self._actions:unknown.append(105+j)
        gold=[j for j,r in enumerate(self.rows) if r[0]==4]
        relic=[j for j,r in enumerate(self.rows) if r[0]==2]
        cards=[j for j,r in enumerate(self.rows) if r[0]==1]
        if self.open:
            b[6]=10
            for i,j in enumerate(cards):
                b[322+6*i:328+6*i]=self.rows[j]
                self._actions[110+i]=('card',81+j)
            self._actions[177]=('back',None)
        else:
            for i,j in enumerate(gold+relic):
                b[322+6*i:328+6*i]=self.rows[j]
                self._actions[110+i]=('claim',81+j)
            if cards:
                i=len(gold+relic)
                b[322+6*i:328+6*i]=[15,0,0,0,0,1];self._actions[110+i]=('open',None)
                if self.known:
                    for y,j in enumerate(cards,i+1):b[322+6*y:328+6*y]=[*self.rows[j][:4],1,0]
            self._actions[171]=('proceed',80+len(self.rows))
        self.view=Frame(self.token,RewardView(tuple(b),tuple(i in self._actions for i in range(189)),
                       'CARD_REWARD' if self.open else 'COMBAT_REWARD',tuple(unknown)))

    def frame(self):
        require(self.active,'Expired mushroom reward')
        return self.view

    def step(self,aid,*,token):
        require(self.active and token==self.token and self.packet==self.provider.peek() and aid in self._actions,'Expired mushroom input')
        what,eid=self._actions[aid];before=self.packet;v=before.base
        if what in ('open','back'):
            self.open=what=='open';self.known=True;self._publish();return self.view
        self.active=False
        if what=='discard':
            f=self.core._current;self.core.step(aid,frame_id=f.frame_id,action_version=f.action_version);after=self.provider.peek()
        else:
            after=self.provider.step(eid)
        w=after.base
        require(after.step_count==before.step_count+1 and v[3:6]==w[3:6],'Mushroom action did not advance one step')
        if what=='proceed':
            require(w[6]==5 and v[:3]==w[:3] and v[16:24]==w[16:24] and v[32:112]==w[32:112] and events.deck(w)==events.deck(v),
                    'Unclaimed mushroom items altered assets')
            return Exit()
        expected=list(v[:112]);d=events.deck(v);remaining=list(self.rows)
        if what=='discard':
            expected[17+aid-105]=0
        else:
            j=eid-81;r=self.rows[j]
            if r[0]==4:expected[2]+=r[1]
            elif r[0]==2:
                i=32+2*int(v[23]);expected[i:i+2]=[MUSHROOM,0];expected[23]+=1
            else:
                expected[22]+=1;d+=((int(r[1]),int(r[2])),)
                if events.CERAMIC in dict(events.relics(v)):expected[2]+=9
            if what=='card':
                remaining=[x for x in remaining if x[0]!=1];self.open=False;self.known=False
            else:remaining.pop(j)
        self.rows=read_rows(after,self.provider)
        require(expected==list(w[:112]) and d==events.deck(w) and self.rows==remaining,'Wrong mushroom fight item or resulting inventory')
        self.active=True;self.packet=after;self._publish();return self.view


class MushroomRewardMixin:
    def _capture(self,source):
        prev=self._prior
        out=super()._capture(source)
        if out.page!='REWARD_UNVERIFIED' or not prev or self._reward is not None:return out
        v,w=prev.state.vector,source.state.vector
        if not (prev.engine_steps+1==out.engine_steps and v[4:10]==(1,20,9,1,3,0) and w[4:10]==(1,20,2,0,3,0)
                and v[3]==w[3] and [v[i] for i in range(993,1253,52) if v[i]]==[FUNGI]*3
                and set(dict(events.relics(w)))<=ALLOW and events.deck(v)==events.deck(w)):return out
        try:self._reward=MushroomReward(self._provider,self._delegate)
        except Unsupported:return out
        return super()._capture(source)
