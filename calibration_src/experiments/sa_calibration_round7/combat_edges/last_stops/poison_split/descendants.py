"""Preserve the five original monster positions after the first large acid child splits."""
from dataclasses import dataclass,replace
from numbers import Integral
from threading import RLock
from ....combat_rewards import split_boss as base
from ....death_family import session as ordinary
from silent_env.runtime import StaleFrameError,UnverifiedSemanticsError

ORDER=(0,2,-1,-1,3)
TYPES=("SPIKE_SLIME_L","INVALID = 0","ACID_SLIME_M","ACID_SLIME_M")
ACID=base.CHILDREN[1]
POISON=ordinary.STATUS["POISON"]


@dataclass(frozen=True)
class Family:
    location:tuple
    child_hp:int
    boss:tuple
    acid:tuple


def lineage(before,f,prior,old_boss,action):
    a,b=before.state.vector,f.state.vector
    if a[3:10]!=b[3:10] or b[5:8]!=(20,9,1):return None
    r=base.ROWS(b)
    if tuple(x[0] for x in r)!=(base.CHILDREN[0],base.INVALID,ordinary.MONSTERS["ACID_SLIME_M"]+1,ordinary.MONSTERS["ACID_SLIME_M"]+1,0):
        return None
    if r[2][2]!=r[3][2] or not r[2][2]:return None
    location=(tuple(b[3:6]),r[0][2])
    if prior and prior.location==location and prior.child_hp==r[2][2]:return prior
    if (old_boss is None or action!=170 or f.engine_steps!=before.engine_steps+1 or b[902]!=a[902]+1
            or not before.supported_actions[170]):return None
    z=base.ROWS(a);acid=z[2]; hp=acid[1]-acid[POISON]
    if (acid[0]!=ACID or acid[4:7]!=(0,0,1) or acid[7]!=base.SPLIT_INTENT or not 0<hp<=acid[2]//2
            or any(acid[k] for k in range(10,52) if k!=POISON) or acid[3]
            or z[0][:3]!=r[0][:3] or r[2][1:3]!=(hp,hp) or r[3][1:3]!=(hp,hp)
            or z[1][0]!=base.INVALID):return None
    ghost=(ACID,0,acid[2],0,1,0,0,base.SPLIT_INTENT,0,0,*([0]*42))
    return Family(location,int(hp),old_boss[1],ghost)


def physical_action(action):
    if 10<=action<60:
        old,card=divmod(action-10,10);return 10+10*ORDER.index(old)+card
    if 75<=action<100:
        old,potion=divmod(action-75,5);return 75+5*ORDER.index(old)+potion
    return action


def attach(owner):
    node=owner
    while not isinstance(node,ordinary.r3.TransitionSession):
        node=next((v for k,v in vars(node).items() if k in ("delegate","base","owner","_owner")),None)
        if node is None:raise ordinary.r3.InterfaceMismatch("Missing combat owner")
    pages=node.pages;engine=pages._backing
    if pages._source is not None or getattr(pages,"_descendants",False):raise ordinary.r3.InterfaceMismatch("Install once before reset")
    previous=pages._publish
    prior=None
    def publish(f):
        nonlocal prior
        last=pages._source;boss=getattr(pages,"_split_boss_row",None)
        old=prior;prior=None;engine._r7_native_slimes=None
        r=previous(f)
        if last is None or not f.state.vector[7] or last.done or f.page!="DELEGATED" or last.page!="DELEGATED":return r
        mark=lineage(last,f,old,boss,getattr(pages,"_last_action",None))
        if not mark:return r
        raw=engine._source._current
        if engine._raw is not raw or raw.raw_base[993:1253]!=f.state.vector[993:1253] or raw.engine_steps!=f.engine_steps:return r
        w=ordinary.r3.ordinary.observer().inspect(engine._source._env)
        actors=w["rows"];rows=base.ROWS(f.state.vector)
        if (w["steps"]!=f.engine_steps or tuple(w["physical_order"])!=ORDER or tuple(m["id"] for m in actors)!=TYPES or
                any((m["hp"],m["max"],m["block"])!=z[1:4] or m["targetable"]!=bool(z[6]) or m["half_dead"]
                    or m["escaping"] or m["will_escape"] for m,z in zip(actors,rows))):
            return r
        prior=mark
        engine._r7_native_slimes=mark
        if f.done:return r
        if (w["over"] or not w["undecided"] or not w["in_battle"] or w["card_queue"] or w["end_queued"] or w["turn_ended"]
                or w["has_horn"] or w["has_specimen"] or f.action_gaps or f.policy_mask!=f.supported_actions):
            return r
        dead={j for j,m in enumerate(actors) if not m["targetable"]}
        if any(j!=1 and (actors[j]["hp"] or actors[j]["block"] or set(actors[j]["powers"])-ordinary.RESIDUAL) for j in dead):return r
        hand=w["input"]==2 and raw.hand_order.active
        if not(hand or w["input"]==1 and not w["queue"]) or not ordinary.checked_bindings(f,raw,engine._source._env,dead,hand):return r
        pages.phase=ordinary.r3.phase.CLEAR
        gaps=("additional_hand_replacement_unverified",) if hand and raw.hand_order.selected else ()
        pages._current=replace(r,supported_actions=f.supported_actions,policy_mask=None if gaps else f.policy_mask,action_gaps=gaps)
        return pages._current
    pages._publish=publish;pages._descendants=True
    return owner


class NativeRows:
    def __init__(self,delegate,engine):
        self.delegate=delegate;self.engine=engine;self._lock=RLock();self._latest=None;self._reverse=None

    def __getattr__(self,name):return getattr(self.delegate,name)

    def _project(self,f):
        mark=getattr(self.engine,"_r7_native_slimes",None)
        self._latest=f;self._reverse=None
        if mark is None:return f
        rows=base.ROWS(f.state.vector)
        native=(rows[0],rows[2],mark.boss,mark.acid,rows[3])
        assert len(mark.boss)==len(mark.acid)==52 and len(f.state.vector)>=1771
        values=list(f.state.vector)
        values[993:1253]=[x for r in native for x in r]
        values[1770]=5
        reverse={physical_action(i):i for i,x in enumerate(f.supported_actions) if x}
        if len(reverse)!=sum(f.supported_actions):raise ordinary.r3.InterfaceMismatch("Colliding physical slime targets")
        mask=tuple(i in reverse for i in range(len(f.supported_actions)))
        self._reverse=reverse
        self._latest=replace(f,state=replace(f.state,vector=tuple(values)),supported_actions=mask,
                             policy_mask=None if f.policy_mask is None else mask)
        return self._latest

    def reset(self,*args,**kwargs):
        with self._lock:return self._project(self.delegate.reset(*args,**kwargs))

    def reset_fixture(self,*args,**kwargs):
        with self._lock:return self._project(self.delegate.reset_fixture(*args,**kwargs))

    def step(self,action_id,*,frame_id,action_version):
        with self._lock:
            if self._reverse is not None:
                if self._latest.frame_id!=frame_id:raise StaleFrameError("The five-position slime decision expired")
                if isinstance(action_id,bool) or not isinstance(action_id,Integral) or action_id not in self._reverse:
                    raise UnverifiedSemanticsError("No action targets this original monster slot")
                action_id=self._reverse[action_id]
            return self._project(self.delegate.step(action_id,frame_id=frame_id,action_version=action_version))
