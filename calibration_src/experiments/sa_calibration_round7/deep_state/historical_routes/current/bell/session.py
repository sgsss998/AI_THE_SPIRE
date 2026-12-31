"""Calling Bell from a real boss chest, with three physically bound passive relics."""
from dataclasses import replace
from uuid import uuid4
from experiments.reward_ui_adapter.adapter import Exit,Frame,RewardView,Unsupported,require
from .....event_rewards import gifts
from .....shop_range import session as bottles

PASSIVE={gifts.event.relic_id(x) for x in ('ANCHOR','THE_COURIER','BIRD_FACED_URN')}
PREVIEW='BOSS_BELL_CURSE_CONFIRM'

def shelf(provider,packet):
    r=provider.backend._current;v=packet.base
    require(r.raw_base==v and r.engine_steps==packet.step_count and r.packet_sha256==r.choice_metadata['packet_sha256']
            and v[3]>=17 and v[4] in (1,2) and v[5:10]==(20,2,0,8,0),'Wrong Bell room')
    rows=[]
    for j,item in enumerate(r.choice_metadata['choices']):
        i=322+6*j;record=v[i:i+6];ref=item['source_ref']
        require(item['slot']==ref['public_slot']==j and ref['container']=='displayed_reward_actions' and ref['base_offset']==i
                and item['sim_action']==81+j and r.backend_mask[81+j] and item['legal'] and item['described']
                and item['parameters']==record[1:5] and record[2:]==(0,0,0,1) and record[0]==item['kind']
                and ((record[0]==2 and item['kind_name']=='RELIC' and record[1] in PASSIVE)
                     or (record[:2]==(6,0) and item['kind_name']=='SKIP')),'Bell physical shelf changed')
        rows.append(tuple(record))
    require(1<=len(rows)<=4 and not any(v[322+6*len(rows):706]) and rows[-1][:2]==(6,0)
            and all(x[0]==2 for x in rows[:-1]) and len({x[1] for x in rows[:-1]})==len(rows)-1
            and not any(x[1] in dict(gifts.event.relics(v)) for x in rows[:-1]),'Ambiguous Bell shelf')
    return tuple(rows)

class Bell:
    def __init__(self,provider,source):
        self.provider=provider;self.preview=True;self.active=True;self.source=source
        self.packet=provider.peek()
        self.rows=shelf(provider,self.packet)
        require(len(self.rows)==4 and not any(p in bottles.OUTSIDE for p in self.packet.base[17:22]),'Bell potions or relics are unbound')
        self.publish()
    def publish(self):
        b=list(self.packet.base);b[322:706]=[0]*384
        self._actions={};self.token=uuid4().hex
        for j,wire in enumerate(b[17:22]):
            if (wire and self.packet.mask146[75+j] and any((b.policy_id,b.simulator_id)==(105+j,75+j)
                    for b in self.provider.backend._current.bindings)):
                self._actions[105+j]=('discard',75+j)
        if self.preview:
            b[22]-=1;b[706+2*int(b[22]):898]=[0]*(192-2*int(b[22]));b[322:328]=[1,gifts.CURSE,0,0,0,0]
            self._actions[172]=('confirm',None);page=PREVIEW
        else:
            for j,row in enumerate(self.rows):
                if row[0]==6:self._actions[171]=('leave',81+j)
                else:b[322+6*j:328+6*j]=row;self._actions[110+j]=('take',81+j)
            page='COMBAT_REWARD'
        self.view=Frame(self.token,RewardView(tuple(b),tuple(i in self._actions for i in range(189)),page,()))
    def frame(self):
        require(self.active,'Expired bell decision');return self.view
    def step(self,action,*,token):
        require(self.active and token==self.token and self.provider.peek()==self.packet and action in self._actions,'Wrong bell source')
        op,k=self._actions[action]
        if op=='confirm':
            self.preview=False;self.publish();return self.frame()
        self.active=False
        old=self.packet
        if op=='discard':
            delegate=self.provider.delegate;frame=delegate._current
            delegate.step(action,frame_id=frame.frame_id,action_version=frame.action_version)
            new=self.provider.peek()
        else:new=self.provider.step(k)
        v,w=old.base,new.base
        require(new.step_count==old.step_count+1 and gifts.event.deck(v)==gifts.event.deck(w) and v[12:15]==w[12:15],'Unexpected bell transition')
        if op=='leave':
            hp=v[0]+int((v[1]-v[0])*.75+.5)
            require(w[:10]==(hp,v[1],v[2],v[3],v[4]+1,20,5,0,8,0) and w[16:23]==v[16:23]
                    and gifts.event.relics(v)==gifts.event.relics(w),'Boss departure or healing differs')
            return Exit()
        current=shelf(self.provider,new)
        if op=='discard':
            expect=list(v[:112]);expect[17+action-105]=0
            require(w[:112]==tuple(expect) and current==self.rows,'Wrong bottle removed')
        else:
            j=k-81;item=self.rows[j][1]
            require(w[:23]==v[:23] and gifts.event.relics(w)==gifts.event.relics(v)+((item,0),)
                    and current==self.rows[:j]+self.rows[j+1:],'Wrong relic obtained')
        self.packet=new;self.rows=current;self.active=True;self.publish();return self.frame()

def install(engine):
    owner=engine._inner.delegate;previous=owner._capture;prior_step=engine.step;pending=None
    def capture(source):
        out=previous(source)
        if pending is None or out.page!='REWARD_UNVERIFIED' or owner._reward is not None:return out
        before=pending.state.vector;now=source.state.vector
        if (source.engine_steps!=pending.engine_steps+1 or now[:6]!=before[:6] or now[6:10]!=(2,0,8,0) or before[6:10]!=(3,0,8,0)
                or now[12:22]!=before[12:22] or gifts.event.relics(now)!=gifts.event.relics(before)+((gifts.BELL,0),)
                or gifts.event.deck(now)!=gifts.event.deck(before)+((gifts.CURSE,0),)):return out
        try:owner._reward=Bell(owner._provider,pending)
        except Unsupported:return out
        return previous(source)
    def advance(a,*,frame_id,action_version):
        nonlocal pending
        f=engine._current
        if f is not None and f.page=='BOSS_RELIC_PICKER' and 110<=a<=112:
            j=322+6*(a-110)
            if f.state.vector[j:j+2]==(2,gifts.BELL):pending=f
        try:return prior_step(a,frame_id=frame_id,action_version=action_version)
        finally:pending=None
    owner._capture=capture;engine.step=advance;return engine

def project(f,e):
    owner=e._inner.delegate._reward
    if not isinstance(owner,Bell) or owner.packet!=owner.provider.peek() or owner.packet.step_count!=f.engine_steps:return f
    if set(i for i,on in enumerate(f.supported_actions) if on)!=set(owner._actions):return f
    v=list(f.state.vector)
    if f.page==PREVIEW:
        v[6]=4;v[1763]=v[22];v[1769]=0;v[2968:3114]=[1]+[0]*145
    return replace(f,state=replace(f.state,vector=tuple(v)),policy_mask=f.supported_actions,action_gaps=())
