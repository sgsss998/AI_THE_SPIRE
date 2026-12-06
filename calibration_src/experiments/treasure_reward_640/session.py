"""Act 1 standard chests. Blue-key ownership is returned after its obtain animation settles."""
from dataclasses import replace
from string import hexdigits
from threading import RLock
from uuid import uuid4

from experiments.common_relic193.rules import RELICS, relic_id
from experiments.public_hand_fees.session import SUFFIX
from experiments.reward_frontier_640.discard_candidate import WristRewardSetup
from experiments.reward_ui_adapter.adapter import Exit, Frame, RewardView, Unsupported, require
from silent_env.action193 import POLICY_VERSION
from silent_env.silent_a20 import PolicyEngine, make_session as upstream

RELIC, GOLD, KEY, LEAVE = 2, 4, 5, 6
FEATURE = '+linked-treasure-rewards-v1'
VALID_RELICS = frozenset(n+1 for name,n in RELICS.items() if name!='INVALID')
SOURCE = 'source_bound_simple_chest'
IDS = {name:relic_id(name) for name in (
    'RING_OF_THE_SNAKE','HOVERING_KITE','EMPTY_CAGE','NEOWS_LAMENT','THE_BOOT','ANCHOR','KUNAI',
    'LETTER_OPENER','VAJRA','NINJA_SCROLL','BLUE_CANDLE','STRAWBERRY','ORICHALCUM','OMAMORI',
    'DREAM_CATCHER','ANCIENT_TEA_SET','WHETSTONE','GOLDEN_IDOL','PHILOSOPHERS_STONE')}
SIMPLE_EQUIP = {IDS[n] for n in ('THE_BOOT','ANCHOR','KUNAI','LETTER_OPENER','VAJRA','NINJA_SCROLL',
                                  'BLUE_CANDLE','STRAWBERRY','ORICHALCUM','OMAMORI','DREAM_CATCHER','ANCIENT_TEA_SET')}


def initial_inventory(v):
    n = int(v[23])
    if n not in (1,2) or n != v[23] or any(v[32+2*n:112]):
        return False
    ids = tuple(v[32:32+2*n:2])
    counters = tuple(v[33:32+2*n:2])
    if n == 1:
        return ids[0] in (IDS['RING_OF_THE_SNAKE'], IDS['EMPTY_CAGE'], IDS['HOVERING_KITE']) and counters == (0,)
    if ids == (IDS['PHILOSOPHERS_STONE'],IDS['GOLDEN_IDOL']):
        return counters == (0,0)
    return ids == (IDS['RING_OF_THE_SNAKE'],IDS['NEOWS_LAMENT']) and counters[0] == 0 and counters[1] in range(5)


def opening(before, after):
    if before is None or before.done or after.done or before.engine_steps+1 != after.engine_steps:
        return False
    v,w=before.state.vector,after.state.vector
    return (v[3]>0 and v[4:10]==(1,20,6,0,6,0) and w[4:10]==(1,20,2,0,6,0)
            and v[30] in (1,2,3) and w[30]==0 and v[31]==1 and v[14]==0 and initial_inventory(v)
            and v[322:334]==(12,0,0,0,0,1,6,0,0,0,0,1) and not any(v[334:706])
            and v[:6]==w[:6] and v[10:30]==w[10:30] and v[31:112]==w[31:112]
            and v[706:898]==w[706:898])


def bound_rows(provider, packet):
    raw=provider.backend._current
    data=packet.base
    meta=raw.choice_metadata
    sha=raw.packet_sha256
    require(isinstance(sha,str) and len(sha)==64 and all(c in hexdigits for c in sha)
            and meta.get('packet_sha256')==sha and raw.engine_steps==packet.step_count and raw.raw_base==data
            and data[4:10]==(1,20,2,0,6,0) and data[16]==2 and data[31]==1 and not packet.event,
            'Treasure room does not match its current public export')
    entries=meta.get('choices')
    require(isinstance(entries,(list,tuple)) and 1<=len(entries)<=4 and not any(data[322+6*len(entries):706])
            and not any(packet.mask146[81+len(entries):]), 'Incomplete or unknown treasure listing')
    result=[]
    for i,entry in enumerate(entries):
        j=322+6*i
        row=data[j:j+6]
        ref=entry['source_ref']
        require(row[0] in (RELIC,GOLD,KEY,LEAVE) and row[2:]==(0,0,0,1)
                and entry['described'] and entry['legal'] and packet.mask146[81+i]==1
                and entry['slot']==ref['public_slot']==i and ref['base_offset']==j
                and ref['container']=='displayed_reward_actions' and entry['sim_action']==81+i
                and entry['kind']==row[0] and entry['parameters']==row[1:5]
                and entry['kind_name']=={2:'RELIC',4:'GOLD',5:'KEY',6:'SKIP'}[row[0]],
                'Unbound treasure item or control')
        kind,arg=int(row[0]),int(row[1])
        require(arg==row[1] and ((kind==KEY and arg==2) or (kind==LEAVE and arg==0)
                or (kind==GOLD and 1<=arg<=100) or (kind==RELIC and arg in VALID_RELICS)), 'Invalid treasure term')
        result.append((kind,arg))
    require(tuple(k for k,_ in result) in ((GOLD,RELIC,KEY,LEAVE),(RELIC,KEY,LEAVE),(GOLD,LEAVE),(LEAVE,)),
            'Expected a single linked relic, optional independent purse and proceed')
    return tuple(result)


class ChestRewards:
    def __init__(self,provider):
        self.provider=provider
        self.packet=provider.peek()
        self.rows=bound_rows(provider,self.packet)
        v=self.packet.base
        labels=tuple('Ring of the Snake' if int(w)==IDS['RING_OF_THE_SNAKE'] else f'other:{int(w)-1}'
                     for w in v[32:32+2*int(v[23]):2])
        require(labels==self.packet.relic_ids,'Treasure holder identities differ across exports')
        require(self.packet.base[14]==0 and initial_inventory(self.packet.base) and any(k==KEY for k,_ in self.rows),
                'Missing unopened chest history or unique link')
        self.identifier=uuid4().hex
        self.active=True
        self._publish()

    def _publish(self):
        data=list(self.packet.base)
        data[322:706]=[0]*384
        link=next((arg for k,arg in self.rows if k==RELIC),0)
        self._actions={}
        unverified=[]
        for i,(kind,arg) in enumerate(self.rows):
            if kind==LEAVE:
                self._actions[171]=('leave',81+i)
                continue
            data[322+6*i:328+6*i]=[kind,arg,link if kind==KEY else 0,0,0,1]
            if kind==RELIC and arg not in SIMPLE_EQUIP:
                unverified.append(110+i)
                continue
            self._actions[110+i]=({GOLD:'gold',KEY:'sapphire',RELIC:'relic'}[kind],81+i)
        for slot,potion in enumerate(data[17:19]):
            if potion:
                unverified.append(105+slot)
        mask=tuple(i in self._actions for i in range(189))
        self.view=Frame((self.identifier,self.packet.step_count),
                        RewardView(tuple(data),mask,'COMBAT_REWARD',tuple(unverified)))

    def frame(self):
        require(self.active,'Expired chest decision')
        return self.view

    def step(self,action,*,token):
        require(self.active and token==self.frame().token and self.provider.peek()==self.packet
                and action in self._actions,'Expired chest transaction or unknown control')
        self.active=False
        effect,eid=self._actions[action]
        old=self.packet
        new=self.provider.step(eid)
        a,b=old.base,new.base
        require(new.step_count==old.step_count+1 and a[3:6]==b[3:6] and a[10:12]==b[10:12]
                and a[706:898]==b[706:898], 'Wrong chest, permanent deck or action count')
        expected=list(a[:112])
        if effect=='leave':
            require(b[6:8]==(5,0) and a[:6]==b[:6] and a[12:26]==b[12:26] and a[32:112]==b[32:112],
                    'Leaving the treasure altered unclaimed property')
            return Exit()
        kind,arg=self.rows[eid-81]
        if kind==GOLD:
            expected[2]+=arg
            remaining=tuple(row for row in self.rows if row[0]!=GOLD)
        else:
            remaining=tuple(row for row in self.rows if row[0] not in (RELIC,KEY))
            if kind==KEY:
                expected[14]=1
            else:
                j=32+2*int(a[23])
                require(arg not in a[32:j:2] and j+1<112,'Duplicate or overflowing chest relic')
                expected[23]+=1
                expected[j:j+2]=[arg,3 if arg==IDS['OMAMORI'] else 0]
                if arg==IDS['STRAWBERRY']:
                    expected[0]+=7
                    expected[1]+=7
        rows=bound_rows(self.provider,new)
        require(rows==remaining and tuple(expected)==b[:112], 'Chest receipt has unexpected assets or linked items')
        self.packet,self.rows,self.active=new,rows,True
        self._publish()
        return self.frame()


class TreasureSetupMixin:
    def _capture(self,source):
        if self._ordinary_run and self._reward is None and opening(self._prior,source):
            try:
                self._reward=ChestRewards(self._provider)
            except Unsupported:
                pass
        frame=super()._capture(source)
        if isinstance(self._reward,ChestRewards):
            self._current=replace(frame,action_gaps=frame.action_gaps+(SOURCE,))
        return self._current


class TreasureSetup(TreasureSetupMixin,WristRewardSetup):
    pass


class TreasureEngine(PolicyEngine):
    setup_class=TreasureSetup


def project_closed_chest(frame):
    v=frame.state.vector
    if (frame.done or frame.action_version!=POLICY_VERSION or frame.page!='DELEGATED' or v[4:10]!=(1,20,6,0,6,0) or v[30] not in (1,2,3)
            or v[322:334]!=(12,0,0,0,0,1,6,0,0,0,0,1) or any(v[334:706])
            or not frame.supported_actions[110] or not frame.supported_actions[171]):
        return frame
    # Proceed is a separate control. Closed chests publish only the Open choice.
    return replace(frame,state=replace(frame.state,vector=v[:328]+(0,)*6+v[334:1769]+(1,)+v[1770:]))


def project(frame):
    frame=project_closed_chest(frame)
    if SOURCE in frame.action_gaps:
        v=frame.state.vector
        slots=sum(bool(v[i]) for i in range(322,706,6))
        expected=tuple(110<=i<110+slots or i==171 for i in range(193))
        if v[16:22]==(2,0,0,0,0,0) and expected==frame.supported_actions:
            frame=replace(frame,policy_mask=expected,action_gaps=tuple(g for g in frame.action_gaps if g not in
                          ('native_reward_legal_oracle_partial','inventory_or_claim_actions_unverified',SOURCE)))
    st=frame.state
    return replace(frame,state=replace(st,state_version=st.state_version.removesuffix(SUFFIX)+FEATURE+SUFFIX))


class TreasureSession:
    def __init__(self,engine=None):
        self.delegate=upstream(TreasureEngine() if engine is None else engine)
        self._frame=None
        self._lock=RLock()

    def reset(self,*args,**kwargs):
        with self._lock:
            self._frame=project(self.delegate.reset(*args,**kwargs))
            return self._frame

    def reset_fixture(self,*args,**kwargs):
        with self._lock:
            self._frame=project(self.delegate.reset_fixture(*args,**kwargs))
            return self._frame

    def step(self,*args,**kwargs):
        with self._lock:
            self._frame=project(self.delegate.step(*args,**kwargs))
            return self._frame

    def route_columns(self,*,frame_id):
        return self.delegate.route_columns(frame_id=frame_id)

    def real_action_mask(self,*,frame_id):
        with self._lock:
            old=self.delegate.real_action_mask(frame_id=frame_id)
            require(self._frame is not None and self._frame.frame_id==frame_id
                    and (old is None or self._frame.policy_mask is None or old==self._frame.policy_mask),
                    'Treasure mask does not belong to this decision')
            return self._frame.policy_mask if old is None else old


make_session=TreasureSession
