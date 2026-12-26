"""Original single-card smithing UI backed by the current game, for four verified sources."""
from dataclasses import dataclass, replace
from numbers import Integral
from uuid import uuid4

from experiments.stolen_gold193.session import GoldEngine
from silent_env.action193 import ACTION_COUNT, CHOICE_COUNT, POLICY_VERSION, choice_action, choice_slot
from silent_env.interface import InterfaceMismatch
from silent_env.observation import schema
from silent_env.runtime import StaleFrameError, UnverifiedSemanticsError
from experiments.action193_grid.session import permitted, witness
from experiments.common_relic193.rules import relic_id

VERSION = '+public-permanent-upgrade-v1'
EVENTS = schema()['enums']['Event']
EVENT_ROWS = {EVENTS[name]+1: option for name,option in (
    ('UPGRADE_SHRINE',0),('OMINOUS_FORGE',0),('LIVING_WALL',2))}
RELICS = {relic_id(x) for x in ('RING_OF_THE_SNAKE','GOLDEN_IDOL','WHETSTONE','PHILOSOPHERS_STONE',
                                  'AKABEKO','COFFEE_DRIPPER','NEOWS_LAMENT','CERAMIC_FISH')}
# Each has an original canUpgrade inherited from AbstractCard and a one-level upgrade.
SINGLE_UPGRADE = frozenset(('Acrobatics','Backflip','Backstab','Blade Dance','Dagger Spray','Dagger Throw',
    'Deadly Poison','Defend_G','Escape Plan','Flechettes','Flying Knee','Heel Hook','Neutralize','Outmaneuver',
    'Skewer','Strike_G','Sucker Punch','Survivor','Unload'))


def bound(raw):
    if raw is None:
        return False
    digest=raw.packet_sha256
    return (isinstance(digest,str) and len(digest)==64 and all(c in '0123456789abcdef' for c in digest)
        and raw.choice_metadata.get('packet_sha256')==digest)


def source_slot(before,raw,action):
    if before is None or before.page!='DELEGATED' or before.done or not bound(raw):
        return None
    v=before.state.vector
    if (v[3]<1 or v[4:6]!=(1,20) or v[7]!=0 or raw.engine_steps!=before.engine_steps
            or raw.state.vector[:32]!=v[:32] or any(k not in RELICS for k in v[32:112:2] if k)):
        return None
    if v[6]==7 and v[8:10]==(2,0):
        slot=1;operation='choose_rest_option';kind=10
    elif v[6]==1 and v[8]==3 and v[9] in EVENT_ROWS:
        slot=EVENT_ROWS[v[9]];operation='choose_event_option';kind=8
    else:
        return None
    match=[b for b in raw.bindings if b.policy_id==action]
    if (len(match)!=1 or (match[0].simulator_id,match[0].choice_row,match[0].operation)!=(81+slot,slot,operation)
            or v[322+6*slot:328+6*slot]!=(kind,slot,0,0,0,1)):
        return None
    return (v[6],v[9])


def deck(v):
    return tuple((int(v[i]),int(v[i+1])) for i in range(706,898,2) if v[i])


def positions(raw,frame,backend,actual):
    """Prove exact public deck occurrence order and the entire current engine candidate list."""
    v=frame.state.vector
    if (frame.done or frame.page!='GRID_UNVERIFIED' or v[4:8]!=(1,20,4,0) or v[26:29]!=(3,1,0)
            or not bound(raw) or raw.engine_steps!=frame.engine_steps or raw.state.vector[:32]!=v[:32]
            or not actual['active'] or actual['steps']!=frame.engine_steps or actual['task']!=3
            or actual['selected']!=0 or actual['required']!=1):
        return None
    cards=deck(v)
    if len(cards)!=v[22] or raw.state.vector[706:898]!=v[706:898]:
        return None
    options=[]
    for i,(cid,upgrade) in enumerate(cards):
        name=backend.CARD_IDS[cid-1]
        if name=='AscendersBane' and not upgrade:
            continue
        if name not in SINGLE_UPGRADE or upgrade not in (0,1):
            return None
        if not upgrade:
            options.append((cid,i))
    size=len(options);rows=raw.choice_metadata.get('choices')
    if (not isinstance(rows,(list,tuple)) or not 1<=size<=CHOICE_COUNT or v[1769]!=size
            or actual['count']!=len(actual['rows']) or len(actual['rows'])!=size or len(rows)!=size
            or set(i for i,a in enumerate(raw.backend_mask) if a and i>=81)!=set(range(81,81+size))):
        return None
    for slot,((cid,index),row,real) in enumerate(zip(options,rows,actual['rows'],strict=True)):
        if (tuple(real)!=(cid-1,False,index) or row['slot']!=slot or row['sim_action']!=81+slot
            or not row['described'] or not row['legal'] or row['kind_name']!='CARD'
            or row['source_ref']['container']!='gc.info.toSelectCards.public_grid' or row['source_ref']['public_slot']!=slot
            or (row['card_identity']['native_id'],row['parameters'][1])!=(backend.CARD_IDS[cid-1],0)
            or v[322+6*slot:328+6*slot]!=(1,cid,0,0,0,1)):
            return None
    return tuple(i for _,i in options)


@dataclass
class Upgrade:
    origin: tuple
    raw: object
    base: object
    positions: tuple
    selected: int|None=None
    next_map: object=None
    next_raw: object=None


class PermanentGridMixin:
    def reset(self,seed,**kwargs):
        with self._lock:
            self._upgrade=None
            return super().reset(seed,**kwargs)

    def reset_fixture(self,request):
        with self._lock:
            self._upgrade=None
            return super().reset_fixture(request)

    def _upgrade_page(self,parent,page,vector,actions):
        self._current=replace(parent,frame_id=str(uuid4()),page=page,state=replace(parent.state,vector=tuple(vector)),
            supported_actions=permitted(actions),policy_mask=None,
            action_gaps=('permanent_upgrade_optional_inputs_unverified',))
        return self._current

    def _show_upgrade(self):
        u=self._upgrade;v=list(u.base.state.vector)
        v[2683:2748]=[2]+[203+i for i in u.positions]+[0]*(64-len(u.positions))
        if u.selected is None:
            return self._upgrade_page(u.base,'PERMANENT_UPGRADE_GRID',v,[choice_action(j) for j in range(len(u.positions))])
        v[28]=1
        for j in range(len(u.positions)):
            v[322+6*j+3]=int(j==u.selected);v[322+6*j+5]=0
        return self._upgrade_page(u.base,'PERMANENT_UPGRADE_CONFIRM',v,(172,))

    def _commit_upgrade(self):
        u=self._upgrade;engine=self._source._env;slot=u.selected
        if positions(u.raw,u.base,self._source._backend,witness().describe(engine))!=u.positions:
            raise InterfaceMismatch('Choice or permanent deck instance changed before confirmation')
        eid=81+slot
        self._current=None
        if not engine.is_valid(eid) or not engine.step(eid) or engine.steps!=u.base.engine_steps+1:
            raise InterfaceMismatch('Current permanent upgrade failed to advance exactly once')
        raw,post=self._refresh(u.raw,eid)
        old=u.base.state.vector;v=post.state.vector
        expected=list(old[706:898]);expected[2*u.positions[slot]+1]+=1
        if (post.page!='DELEGATED' or v[6]!=5 or v[:6]!=old[:6] or v[7:9]!=old[7:9]
                or v[10:26]!=old[10:26] or v[32:322]!=old[32:322]
                or v[706:898]!=tuple(expected) or v[2586:2683]!=old[2586:2683]):
            raise InterfaceMismatch('Result did not upgrade exactly the public target with unchanged resources')
        u.next_map,u.next_raw=post,raw
        out=list(old);out[706:898]=v[706:898];out[1763]=v[1763]
        out[6],out[9]=u.origin;out[26:29]=[0,0,0]
        rest=u.origin[0]==7
        out[2683:2748]=[2]+[0]*64
        out[322:706]=[0]*384;out[1769]=0 if rest else 1
        out[2968:3114]=([1,0] if rest else [2,1])+[0]*144
        if not rest:out[322:328]=[8,0,0,0,0,1]
        return self._upgrade_page(post,'PERMANENT_UPGRADE_RESULT',out,(171 if rest else 110,))

    def step(self,action_id,*,frame_id,action_version):
        with self._lock:
            u=getattr(self,'_upgrade',None)
            if u is None:
                before=self._current
                if before is None or self._raw is not self._source._current:
                    origin=None
                else:
                    origin=source_slot(before,self._raw,action_id)
                after=super().step(action_id,frame_id=frame_id,action_version=action_version)
                if origin is None or after.page!='GRID_UNVERIFIED' or self._raw is not self._source._current:
                    return after
                old=before.state.vector;v=after.state.vector
                if not (after.engine_steps==before.engine_steps+1 and v[:6]==old[:6] and v[7:9]==old[7:9]
                        and v[10:26]==old[10:26] and v[32:322]==old[32:322] and deck(v)==deck(old)
                        and self._inner.delegate._grid_origin is None and not self._inner.delegate._event_pending):
                    return after
                pts=positions(self._raw,after,self._source._backend,witness().describe(self._source._env))
                if pts is None:return after
                self._upgrade=Upgrade(origin,self._raw,after,pts)
                return self._show_upgrade()
            frame=self._current
            if frame is None or frame_id!=frame.frame_id:
                raise StaleFrameError('Expected current permanent upgrade decision')
            if action_version!=POLICY_VERSION:
                raise InterfaceMismatch('Expected the A193 action version')
            if (isinstance(action_id,bool) or not isinstance(action_id,Integral)
                    or not 0<=action_id<ACTION_COUNT or not frame.supported_actions[action_id]):
                raise UnverifiedSemanticsError('Unsupported input on this upgrade decision')
            raw=u.next_raw if u.next_map is not None else u.raw
            if raw is not self._source._current or raw is not self._raw or self._source._env.steps!=raw.engine_steps:
                raise StaleFrameError('Permanent upgrade source changed')
            if u.next_map is not None:
                self._upgrade=None;self._current=u.next_map
                return self._current
            if u.selected is None:
                u.selected=choice_slot(action_id)
                return self._show_upgrade()
            return self._commit_upgrade()


class PermanentGridEngine(PermanentGridMixin,GoldEngine):
    pass


def make_session():
    from silent_env import silent_a20
    return silent_a20.make_session(PermanentGridEngine())
