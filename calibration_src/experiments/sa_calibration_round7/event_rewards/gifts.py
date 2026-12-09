"""The original Neow swap with Tiny House or Calling Bell."""
from dataclasses import replace
from uuid import uuid4
from experiments.common_relic193.rules import START
from experiments.reward_relic_scope.session import _OrdinaryRewardControls,ScopedRewardUI
from experiments.reward_ui_adapter.adapter import RewardSession,Exit,Frame,RewardView,Unsupported,require
from ..event_results import session as event
from . import session as items
from .upgrades import shuffled

HOUSE=event.relic_id('TINY_HOUSE')
BELL=event.relic_id('CALLING_BELL')
CURSE=event.schema()['enums']['CardId']['CURSE_OF_THE_BELL']+1
EXTRA={event.relic_id('SUNDIAL'):1,event.relic_id('THE_COURIER'):0,event.relic_id('TOXIC_EGG'):0,
       event.relic_id('MOLTEN_EGG'):0,event.relic_id('FROZEN_EGG'):0,event.relic_id('DARKSTONE_PERIAPT'):0}
EXTRA.update({event.relic_id(k):n for k,n in {'WHITE_BEAST_STATUE':0,'WING_BOOTS':4,'POTION_BELT':0,
    'OLD_COIN':0,'INCENSE_BURNER':1,'GIRYA':1,'INK_BOTTLE':1,'MATRYOSHKA':3,'DU_VU_DOLL':0}.items()})
BELT=event.relic_id('POTION_BELT')
OLD_COIN=event.relic_id('OLD_COIN')
DOLL=event.relic_id('DU_VU_DOLL')
PAINT=event.relic_id('WAR_PAINT')
EXTRA[PAINT]=0
CHARGES=items.IMMEDIATE|EXTRA
IDENTITY=event.schema()['enums']['Event']['NEOW']+1


def is_gift(before,after,aid,seed):
    if (before is None or before.done or after.done or before.engine_steps+1!=after.engine_steps or aid!=84):
        return None
    a,b=before.state.vector,after.state.vector
    if not (a[:10]==(59,66,99,0,1,20,1,0,10,IDENTITY) and b[3:10]==(0,1,20,2,0,10,0)
            and event.relics(a)==((event.relic_id('RING_OF_THE_SNAKE'),0),) and b[23]==1 and b[33]==0
            and a[16:22]==b[16:22]==(2,0,0,0,0,0) and event.deck(a)==tuple((face,0) for face in START)):
        return None
    d=event.deck(b)
    if b[32]==HOUSE and b[:3]==(64,71,99) and tuple(k for k,_ in d)==START:
        if [i for i,(_,n) in enumerate(d) if n==1]==shuffled(seed,range(1,len(d)))[:1] and sum(n for _,n in d)==1:
            return HOUSE
    if b[32]==BELL and b[:3]==a[:3] and d==event.deck(a)+((CURSE,0),):
        return BELL
    return None


def physical(provider,packet):
    b=packet.base
    raw=provider.backend._current
    require(raw.raw_base==b and raw.engine_steps==packet.step_count and len(raw.packet_sha256)==64
            and raw.choice_metadata['packet_sha256']==raw.packet_sha256 and not packet.event and b[3:10]==(0,1,20,2,0,10,0),
            'Missing current Neow reward transaction')
    result=[]
    for i,row in enumerate(raw.choice_metadata['choices']):
        j=322+6*i
        r=b[j:j+6]
        ref=row['source_ref']
        require(row['slot']==ref['public_slot']==i and ref['base_offset']==j and ref['container']=='displayed_reward_actions'
                and row['sim_action']==81+i and row['kind']==r[0] and row['parameters']==r[1:5]
                and row['described'] and row['legal']==r[5]==packet.mask146[81+i], 'Unbound gift row')
        if r[0]==1:
            card=row['card_identity']
            require(card['observation_id']==r[1] and card['native_id']==provider.backend._backend.CARD_IDS[int(r[1])-1],
                    'Missing exact offered card')
        result.append(tuple(r))
    require(not any(b[322+6*len(result):706]) and result[-1]==(6,0,0,0,0,1),'Gift listing did not end in proceed')
    return result


class HouseControls(_OrdinaryRewardControls):
    def __init__(self,provider):
        self.provider=provider
        p=provider.peek()
        self.baseline=(HOUSE,0)
        self.last=None
        r=physical(provider,p)
        require([x[0] for x in r]==[4,1,1,1,3,6] and r[0][1:]==(50,0,0,0,1),'Wrong house offers')
        self._raw(p)

    def _raw(self,p):
        r=physical(self.provider,p)
        v=p.base
        require(event.relics(v)==((HOUSE,0),) and v[16]==2 and v[31]==1 and len(r)<=6,
                'House inventory changed')
        stripped=list(v)
        stripped[8]=5
        stripped[23]=0
        stripped[32:112]=[0]*80
        self.last=p
        return replace(p,base=tuple(stripped),relic_ids=())


class TinyHouseReward(ScopedRewardUI):
    def __init__(self,provider):
        self.checked=HouseControls(provider)
        RewardSession.__init__(self,self.checked)

    def frame(self):
        frame=super().frame()
        v=list(frame.policy.base1761)
        v[8]=self.checked.last.base[8]
        return replace(frame,policy=replace(frame.policy,base1761=tuple(v)))


class BellReward:
    def __init__(self,provider):
        self.provider=provider
        self.packet=provider.peek()
        self.preview=True
        self.active=True
        self.rows=physical(provider,self.packet)
        require(len(self.rows)==4 and all(r[0]==2 and r[2:]==(0,0,0,1) for r in self.rows[:-1]),'Expected three Bell relics')
        self._publish()

    def _publish(self):
        b=list(self.packet.base)
        b[322:706]=[0]*384
        self.token=uuid4().hex
        self._actions={}
        missing=[]
        if self.preview:
            # The source is a reward packet until the public confirmation renderer runs.
            b[22]-=1
            b[706+2*int(b[22]):898]=[0]*(192-2*int(b[22]))
            b[322:328]=[1,CURSE,0,0,0,0]
            self._actions[172]=('confirm',None)
            page='NEOW_BELL_CURSE_CONFIRM'
        else:
            for i,r in enumerate(self.rows):
                if r[0]==6:
                    self._actions[171]=('leave',81+i)
                    continue
                available=r[1] in CHARGES and r[1] not in dict(event.relics(b)) and r[5]
                b[322+6*i:328+6*i]=[*r[:5],int(bool(available))]
                if available:
                    self._actions[110+i]=('relic',81+i)
                else:
                    missing.append(110+i)
            page='COMBAT_REWARD'
        self.view=Frame(self.token,RewardView(tuple(b),tuple(i in self._actions for i in range(189)),page,tuple(missing)))

    def frame(self):
        require(self.active,'Expired Bell reward')
        return self.view

    def step(self,aid,*,token):
        require(self.active and token==self.token and self.provider.peek()==self.packet and aid in self._actions,
                'Expired Bell choice')
        kind,index=self._actions[aid]
        if kind=='confirm':
            self.preview=False
            self._publish()
            return self.view
        self.active=False
        old=self.packet
        new=self.provider.step(index)
        v,w=old.base,new.base
        before_cards=event.deck(v)
        after_cards=event.deck(w)
        require(new.step_count==old.step_count+1 and v[3:6]==w[3:6],
                'Wrong Bell transition')
        if kind=='leave':
            require(w[6]==5 and v[:6]==w[:6] and event.relics(w)==event.relics(v) and w[16:22]==v[16:22] and before_cards==after_cards,
                    'Unclaimed Bell relics changed inventory')
            return Exit()
        item=int(self.rows[index-81][1]);increase=items.STRAWBERRY.get(item,0)
        if item==PAINT:
            eligible=[i for i,(face,level) in enumerate(before_cards) if level==0 and event.TYPES[str(face-1)]=='SKILL']
            positions=shuffled(self.provider.backend._env.seed,eligible)[:2]
            expected=tuple((face,n+int(i in positions)) for i,(face,n) in enumerate(before_cards))
        else:
            expected=before_cards
        require(after_cards==expected,'Wrong permanent card instance upgraded by Bell relic')
        gold=300 if item==OLD_COIN else 0
        charges=(1+sum(event.TYPES[str(k-1)]=='CURSE' for k,_ in event.deck(v))) if item==DOLL else CHARGES[item]
        require(w[:3]==(v[0]+increase,v[1]+increase,v[2]+gold) and w[17:22]==v[17:22]
                and w[16]==v[16]+2*int(item==BELT) and event.relics(w)==event.relics(v)+((item,charges),),
                'Wrong Bell relic, inventory, gold or counter')
        expected=self.rows[:index-81]+self.rows[index-80:]
        self.rows=physical(self.provider,new)
        require(self.rows==expected,'Wrong Bell shelf after taking one item')
        self.packet=new;self.active=True
        self._publish()
        return self.view


class GiftRewardMixin:
    def _capture(self,source):
        t=self._transition
        if t and self._reward is None:
            gift=is_gift(self._prior,source,t[1],self._provider.backend._env.seed)
            if gift:
                try:
                    self._reward=(TinyHouseReward if gift==HOUSE else BellReward)(self._provider)
                except Unsupported:
                    pass
        out=super()._capture(source)
        if out.page=='NEOW_BELL_CURSE_CONFIRM':
            v=list(out.state.vector)
            v[1763]=v[22]
            v[1769]=0
            v[2968:3114]=[1]+[0]*145
            self._current=replace(out,state=replace(out.state,vector=tuple(v)),policy_mask=out.supported_actions,action_gaps=())
            return self._current
        return out


def project_bell(frame):
    if frame.page!='NEOW_BELL_CURSE_CONFIRM':
        return frame
    require([i for i,ok in enumerate(frame.supported_actions) if ok]==[172] and
            frame.state.vector[22]==frame.state.vector[1763]==13 and frame.state.vector[323]==CURSE,
            'Incorrect Bell preview or action projection')
    v=list(frame.state.vector)
    v[6]=4
    return replace(frame,state=replace(frame.state,vector=tuple(v)),policy_mask=frame.supported_actions,action_gaps=())
