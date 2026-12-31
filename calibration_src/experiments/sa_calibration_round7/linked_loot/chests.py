"""Standard linked sapphire chests, potions already held, and a real Bottled Flame card picker."""
from uuid import uuid4
from dataclasses import replace
from experiments.reward_ui_adapter.adapter import require,Unsupported,Frame,Exit,RewardView
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from experiments.treasure_reward_640 import session as legacy
from ..combat_rewards.ambush import OUTSIDE
from ..combat_rewards.session import ALLOWED
from ..event_results import session as events
from . import bottle

BELT=events.relic_id('POTION_BELT')
HELD=ALLOWED|{events.relic_id('QUESTION_CARD')}
COUNTERS={events.relic_id(k):n for k,n in [('THE_COURIER',0),('MERCURY_HOURGLASS',0),('INK_BOTTLE',1),('SUNDIAL',1),('BLOOD_VIAL',0),('POTION_BELT',0),('BOTTLED_FLAME',0)]}

def eligible(v):
    held=events.relics(v)
    return 1<=len(held)<=39 and len(dict(held))==len(held) and set(dict(held))<=HELD

opening=_local_dependencies(legacy.opening,initial_inventory=eligible)


def rows(provider,p):
    b=p.base;raw=provider.backend._current
    require(raw.raw_base==b and raw.engine_steps==p.step_count and raw.packet_sha256==raw.choice_metadata['packet_sha256']
            and len(raw.packet_sha256)==64 and b[5:10]==(20,2,0,6,0) and not p.event and b[16] in (2,4),'Wrong chest source')
    result=[]
    for i,d in enumerate(raw.choice_metadata['choices']):
        k=322+6*i;r=b[k:k+6];ref=d['source_ref']
        kind=int(r[0]);arg=int(r[1])
        require(d['slot']==ref['public_slot']==i and ref['base_offset']==k and ref['container']=='displayed_reward_actions'
                and d['kind']==kind and d['kind_name']=={2:'RELIC',4:'GOLD',5:'KEY',6:'SKIP'}.get(kind)
                and d['described'] and d['legal'] and d['sim_action']==81+i and d['parameters']==r[1:5]
                and p.mask146[81+i] and r[2:]==(0,0,0,1) and (kind!=5 or arg==2),'Wrong chest physical row')
        result.append((kind,arg))
    require(tuple(k for k,v in result) in ((4,2,5,6),(2,5,6),(4,6),(6,)) and result[-1]==(6,0)
            and not any(b[322+6*len(result):706]) and not any(p.mask146[81+len(result):]),'Unrecognized chest items')
    return result


class Chest:
    def __init__(self,provider,core):
        self.provider=provider;self.core=core;self.p=provider.peek();self.rows=rows(provider,self.p)
        drops=[n for k,n in self.rows if k==2]
        require(len(drops)==1 and drops[0] in COUNTERS and drops[0] not in dict(events.relics(self.p.base))
                and (drops[0]!=bottle.FLAME or not set(dict(events.relics(self.p.base)))&bottle.BOTTLES),'Unverified treasure relic')
        self.active=True;self.selecting=False;self._publish()

    def _publish(self):
        b=list(self.p.base);b[322:706]=[0]*384
        self._actions={};unknown=[]
        if self.selecting:
            visible=self.provider.backend._chest_bottle;require(bool(visible),'Missing original attack grid')
            for j,(loc,internal) in enumerate(visible):
                k=322+6*internal
                b[322+6*j:328+6*j]=self.p.base[k:k+6]
                self._actions[110+j]=('bottle',81+internal)
        else:
            relic=next((n for k,n in self.rows if k==2),0)
            for i,(k,n) in enumerate(self.rows):
                if k!=6:b[322+6*i:328+6*i]=[k,n,relic if k==5 else 0,0,0,1]
                self._actions[171 if k==6 else 110+i]=({2:'relic',4:'gold',5:'key',6:'leave'}[k],81+i)
        for i in range(int(b[16])):
            if b[17+i]:
                if any(m.policy_id==105+i and m.simulator_id==75+i for m in self.core._current.action_bindings):
                    self._actions[105+i]=('discard',75+i)
                else:unknown.append(105+i)
                if b[17+i] in OUTSIDE:unknown.append(70+i)
        self.token=uuid4().hex
        self.view=Frame(self.token,RewardView(tuple(b),tuple(i in self._actions for i in range(189)),
                                     'CHEST_BOTTLE_ATTACK' if self.selecting else 'COMBAT_REWARD',tuple(unknown)))

    def frame(self):
        require(self.active,'Expired chest page');return self.view

    def step(self,a,*,token):
        require(self.active and token==self.token and a in self._actions and self.provider.peek()==self.p,'Expired chest input')
        self.active=False;op,eid=self._actions[a];v=self.p.base;steps=self.p.step_count
        remain=self.rows.copy();expect=list(v[:112])
        if op in ('bottle','discard'):
            src=self.core._current
            if op=='bottle':
                loc,internal=self.provider.backend._chest_bottle[a-110]
                require(81+internal==eid,'Wrong bottled attack row')
                self.core.step(110+internal,frame_id=src.frame_id,action_version=src.action_version)
                check=bottle.observer().deck(self.provider.backend._env)
                require([i for i,c in enumerate(check) if c[3]]==[loc],'Wrong physical attack bottled')
                self.selecting=False
            else:
                self.core.step(a,frame_id=src.frame_id,action_version=src.action_version);expect[17+a-105]=0
            self.p=self.provider.peek()
        else:
            self.p=self.provider.step(eid)
            k,n=self.rows[eid-81]
            if op=='gold':expect[2]+=n;remain.pop(eid-81)
            if op in ('key','relic'):
                remain=[x for x in remain if x[0] not in (2,5)]
                if op=='key':expect[14]=1
                else:
                    i=32+2*int(v[23]);expect[i:i+2]=[n,COUNTERS[n]];expect[23]+=1
                    if n==BELT:expect[16]+=2
                    self.selecting=n==bottle.FLAME
        w=self.p.base
        require(steps+1==self.p.step_count and tuple(expect[:6])==w[:6] and tuple(expect[10:26])==w[10:26]
                and tuple(expect[32:112])==w[32:112] and events.deck(v)==events.deck(w),'Wrong chest asset or item settlement')
        if op=='leave':
            require(w[6]==5,'Chest exit did not reach map')
            return Exit()
        if self.selecting:
            require(w[6:10]==(4,0,6,0) and w[26:29]==(7,1,0),'No matching attack picker')
            self.rows=remain
        else:
            self.rows=rows(self.provider,self.p)
            require(self.rows==remain,'An independent item or a linked key was handled incorrectly')
        self.active=True;self._publish();return self.view


class ChestMixin:
    def _capture(self,source):
        before=self._prior;pending=self._reward;f=super()._capture(source)
        if isinstance(pending,Chest) and pending.active and pending.selecting and source.state.vector[6:10]==(4,0,6,0):
            view=pending.frame().policy
            if self._provider.peek()!=pending.p:return f
            self._reward=pending
            vec=list(f.state.vector);vec[:1761]=view.base1761
            self._current=replace(f,page=view.page,state=replace(f.state,vector=tuple(vec)),supported_actions=tuple(view.mask189),policy_mask=None,
                                  action_gaps=tuple('chest_grid_inventory' for _ in view.unknown_actions[:1]))
            return self._current
        if f.page=='REWARD_UNVERIFIED' and self._reward is None and opening(before,source):
            try:self._reward=Chest(self._provider,self._delegate)
            except Unsupported:return f
            return super()._capture(source)
        return f
