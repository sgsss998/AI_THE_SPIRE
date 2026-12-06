"""Keep the actual relic identities and counters throughout an ordinary reward transaction."""
from dataclasses import replace
from threading import RLock
from silent_env.action193 import choice_action
from silent_env.interface import InterfaceMismatch
from experiments.ordinary_events193.combined import CombinedEngine
from experiments.ordinary_events193.session import EventSession,Resources
from experiments.remaining_neow193.session import Session as OpeningVersion
from experiments.reward_relic_scope.session import ScopedRewardUI,_OrdinaryRewardControls
from experiments.reward_ui_adapter.adapter import RewardSession,Unsupported,require
from experiments.common_relic193.rules import relic_id
from experiments.public_hand_fees.session import SUFFIX
RING=relic_id('RING_OF_THE_SNAKE')
CAGE=relic_id('EMPTY_CAGE')
NUNCHAKU=relic_id('NUNCHAKU')
OTHER={relic_id(r) for r in ('SMILING_MASK','WHETSTONE','REGAL_PILLOW','AKABEKO','CALIPERS')}
FEATURE='+ordinary-reward-inventory-v1'

def inventory(v):
    n=int(v[23])
    if n!=v[23] or n not in (1,2) or any(v[32+n*2:112]):
        return None
    rows=tuple(v[32:32+n*2])
    if rows==(CAGE,0):
        return rows
    if n!=2 or rows[:2]!=(RING,0):
        return None
    if rows[2] in OTHER and rows[3]==0:
        return rows
    if rows[2]==NUNCHAKU and rows[3]==int(rows[3]) and 1<=rows[3]<=10:
        return rows
    return None

class RewardControls(_OrdinaryRewardControls):
    def __init__(self,provider):
        self.provider=provider
        self.baseline=inventory(provider.peek().base)
        self.last=None
        self._raw(provider.peek())

    def _raw(self,pkt):
        v=pkt.base;rows=inventory(v)
        require(rows and self.baseline==rows and v[3]>0 and v[4:10]==(1,20,2,0,5,0) and not pkt.event,
                'Unsupported inventory or reward outside ordinary combat')
        names=tuple('Ring of the Snake' if x==RING else f'other:{int(x)-1}' for x in rows[::2])
        require(names==pkt.relic_ids,'Reward and inventory identities disagree')
        self.last=pkt
        # Shared controls parse a no-relic gold/card/potion layout. The public frame restores these exact coordinates.
        plain=list(v);plain[23]=0;plain[32:112]=[0]*80
        return replace(pkt,base=tuple(plain),relic_ids=())

class RewardPage(ScopedRewardUI):
    def __init__(self,p):
        self.checked=RewardControls(p)
        RewardSession.__init__(self,self.checked)

def plain_victory(prior,next_):
    if prior is None or prior.done or next_.done or next_.engine_steps!=prior.engine_steps+1:
        return False
    a,b=prior.state.vector,next_.state.vector
    if (a[3]<=0 or a[4:10]!=(1,20,9,1,5,0) or b[4:10]!=(1,20,2,0,5,0)
            or a[:6]!=b[:6] or a[10:26]!=b[10:26] or a[706:898]!=b[706:898]):
        return False
    old,new=inventory(a),inventory(b)
    if not old or not new or old[::2]!=new[::2]:
        return False
    if old!=new and not (len(old)==4 and old[2]==NUNCHAKU and new[3]==old[3]%10+1):
        return False
    return True

class InventorySetup(Resources):
    def _capture(self,source):
        if self._reward is None and plain_victory(self._prior,source):
            try:
                self._reward=RewardPage(self._provider)
            except Unsupported:
                pass
        return super()._capture(source)

class InventoryEngine(CombinedEngine):
    setup_class=InventorySetup

def next_columns(f):
    v=f.state.vector
    if (f.page!='DELEGATED' or f.done or v[3]<1 or v[4:8]!=(1,20,5,0) or not inventory(v)
            or v[10]!=int(v[10]) or v[11]!=int(v[11]) or not 0<=v[10]<7 or not 0<=v[11]<14):
        return None
    x,y=int(v[10]),int(v[11])
    pos=112+2*(7*y+x)
    edges=v[pos+1]
    if not v[pos] or edges!=int(edges) or not 1<=edges<=7:
        raise InterfaceMismatch('Displayed current room lacks ordinary routes')
    dest=tuple(x+dx for bit,dx in enumerate((-1,0,1)) if int(edges)&(1<<bit))
    if not dest or any(not 0<=d<7 for d in dest) or any(v[364:706]):
        raise InterfaceMismatch('Unexpected reachable map position')
    for col in range(7):
        room=v[112+2*(7*(y+1)+col)]
        target=v[322+6*col:328+6*col]
        if col in dest:
            if not room or target!=(7,col,room,0,0,1):
                raise InterfaceMismatch('A reachable map node lacks its matching choice row')
        elif any(target):
            raise InterfaceMismatch('Unexpected choice for an unreachable map column')
    buttons={choice_action(i) for i in range(len(dest))}
    domain={choice_action(i) for i in range(64)}
    if v[1769] not in (7,len(dest)) or any(mask is not None and
            {i for i in domain if mask[i]}!=buttons for mask in (f.supported_actions,f.policy_mask)):
        raise InterfaceMismatch('The visible columns and dense map buttons disagree')
    return dest

class InventorySession(OpeningVersion):
    def __init__(self,delegate):
        super().__init__(delegate)
        self._map_lock=RLock()
        self._map_frame=None
        self._columns=None
        self._normal=False

    def _tag(self,f):
        f=OpeningVersion._tag(f)
        self._map_frame=f.frame_id
        self._columns=next_columns(f) if self._normal else None
        v=f.state.vector
        if self._columns is not None:
            v=v[:1769]+(len(self._columns),)+v[1770:]
        version=f.state.state_version.removesuffix(SUFFIX)+FEATURE+'+ordinary-map-route-count-v1'+SUFFIX
        return replace(f,state=replace(f.state,vector=v,state_version=version))

    def reset(self,seed,*,ascension=20,final_act=True):
        with self._map_lock:
            self._normal=(ascension==20 and final_act is True)
            return super().reset(seed,ascension=ascension,final_act=final_act)

    def reset_fixture(self,request):
        with self._map_lock:
            self._normal=False
            return super().reset_fixture(request)

    def step(self,*args,**kwargs):
        with self._map_lock:
            return super().step(*args,**kwargs)

    def route_columns(self,*,frame_id):
        with self._map_lock:
            previous=self.delegate.route_columns(frame_id=frame_id)
            return self._columns if frame_id==self._map_frame and self._columns is not None else previous

def make_session(backing=None):
    if backing is not None and not isinstance(backing,InventoryEngine):
        raise TypeError('Expected the ordinary-reward game')
    return InventorySession(EventSession(InventoryEngine() if backing is None else backing))
