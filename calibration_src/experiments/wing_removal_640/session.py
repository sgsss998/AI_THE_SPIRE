"""A193 candidate for Golden Wing's nonlethal prayer and one physical permanent-card removal."""
from dataclasses import dataclass, replace
from functools import lru_cache
from hashlib import sha256
import importlib.util
import json
from numbers import Integral
from pathlib import Path
from uuid import uuid4

from experiments.action193_grid.session import permitted, witness
from experiments.grid_sources193.session import WING
from experiments.permanent_grid193.session import bound, deck
from experiments.public_hand_fees.session import SUFFIX
from silent_env.action193 import ACTION_COUNT, POLICY_VERSION, choice_action, choice_slot
from silent_env.interface import InterfaceMismatch
from silent_env.observation import schema
from silent_env.runtime import StaleFrameError, UnverifiedSemanticsError
from silent_env.silent_a20 import PolicyEngine, make_session as ordinary

VERSION = '+golden-wing-instance-removal-v1'
HERE = Path(__file__).resolve().parent
BUILD = HERE/'build/eea5cb2d-e2dc-428e-9538-76b06196c782/BUILD.json'
PIN = '49ee460623a853c9168694f25321e7939ec5dda9bcf425bf3b311ed3f9056560'
NEVER_REMOVE = {'AscendersBane', 'CurseOfTheBell', 'Necronomicurse'}
RELIC = schema()['enums']['RelicId']
# Original damage and master-deck callbacks with separate public effects.
UNREVIEWED_RELICS = {RELIC[k]+1 for k in ('THE_BOOT','TORII','TUNGSTEN_ROD','RUNIC_CUBE','EMOTION_CHIP',
    'SELF_FORMING_CLAY','CENTENNIAL_PUZZLE','MEAT_ON_THE_BONE','RED_SKULL','DU_VU_DOLL')}
BOTTLES = tuple(RELIC[k]+1 for k in ('BOTTLED_FLAME','BOTTLED_LIGHTNING','BOTTLED_TORNADO'))


@lru_cache(maxsize=1)
def observer():
    if sha256(BUILD.read_bytes()).hexdigest() != PIN:
        raise InterfaceMismatch('Different permanent-deck observer receipt')
    info = json.loads(BUILD.read_bytes())
    path = BUILD.parent / info['file']
    if sha256(path.read_bytes()).hexdigest() != info['sha256']:
        raise InterfaceMismatch('Different permanent-deck observer binary')
    spec = importlib.util.spec_from_file_location(info['name'], path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def quote(frame, raw):
    if frame is None or frame.page!='DELEGATED' or frame.done or not bound(raw) or raw.engine_steps!=frame.engine_steps:
        return False
    v=frame.state.vector
    if (v[4:10]!=(1,20,1,0,3,WING) or v[3]<1 or v[0]<=7 or v[7:10]!=raw.raw_base[7:10]
            or v[706:898]!=raw.raw_base[706:898] or v[22]!=len(deck(v))
            or UNREVIEWED_RELICS.intersection(v[32:112:2])):
        return False
    bindings=tuple((b.policy_id,b.simulator_id,b.choice_row,b.operation) for b in raw.bindings if 81<=b.simulator_id<97)
    return (bindings==((110,81,0,'choose_event_option'),(111,83,2,'choose_event_option'))
            and tuple(i for i,row in enumerate(raw.choice_metadata['choices']) if row['legal'])==(0,2)
            and v[322:328]==(8,0,0,0,0,1) and frame.supported_actions[110])


def current_deck(eng):
    return tuple(tuple(x) for x in observer().deck(eng._source._env))


def candidates(eng, frame, raw, cards):
    v=frame.state.vector
    if (frame.page!='GRID_UNVERIFIED' or frame.done or not bound(raw) or raw is not eng._source._current
            or raw.engine_steps!=frame.engine_steps or raw.raw_base[706:898]!=v[706:898]
            or v[6:8]!=(4,0) or v[26:29]!=(4,1,0)
            or len(cards)!=v[22] or tuple(row[:2] for row in cards)!=deck(v)):
        return None
    if v[2586]==2 and tuple(row[2] for row in cards)!=v[2587:2587+len(cards)]:
        return None
    # Use an independently established public bottle position or leave the wrapper inactive.
    if v[3114]!=2:
        return None
    bottle_positions={i for i,c in enumerate(cards) if c[3]}
    refs=v[3115:3118]
    if ({int(ref)-1 for ref in refs if ref}!=bottle_positions or
            any((k in v[32:112:2])!=bool(ref) for k,ref in zip(BOTTLES,refs))):
        return None
    # The native simulator does not shift bottle indices on every curse-removal branch.
    if bottle_positions:
        return None
    names=eng._source._backend.CARD_IDS
    physical=tuple(i for i,c in enumerate(cards) if names[c[0]-1] not in NEVER_REMOVE and i not in bottle_positions)
    n=len(physical)
    actual=witness().describe(eng._source._env)
    meta=raw.choice_metadata['choices']
    if (not 1<=n<=64 or not actual['active'] or actual['steps']!=frame.engine_steps or
            (actual['task'],actual['required'],actual['selected'])!=(4,1,0) or
            not n==actual['count']==len(actual['rows'])==len(meta)==v[1769] or
            set(i for i,x in enumerate(raw.backend_mask) if x and 81<=i<=144)!=set(range(81,81+n))):
        return None
    for j,(pos,row,native) in enumerate(zip(physical,meta,actual['rows'])):
        cid,up=cards[pos][:2]
        if (tuple(native)!=(cid-1,bool(up),pos) or not row['described'] or not row['legal'] or row['kind_name']!='CARD'
                or (row['slot'],row['sim_action'])!=(j,81+j) or row['parameters'][:2]!=(cid,up)
                or row['card_identity']['native_id']!=names[cid-1]
                or (row['source_ref']['container'],row['source_ref']['public_slot'])!=('gc.info.toSelectCards.public_grid',j)
                or v[322+6*j:328+6*j]!=(1,cid,up,0,0,1)):
            return None
    return physical


@dataclass
class Removal:
    offer: object
    base: object
    raw: object
    cards: tuple
    positions: tuple
    selected: int|None=None
    map: object=None
    final_raw: object=None


def checked_survivors(before, after, position):
    if not 0<=position<len(before) or after!=before[:position]+before[position+1:]:
        raise InterfaceMismatch('Card identity, upgrade, persistent value or bottle changed on another card')


class WingRemovalMixin:
    def reset(self,seed,**kwargs):
        with self._lock:
            self._wing=None
            return super().reset(seed,**kwargs)

    def reset_fixture(self,request):
        with self._lock:
            self._wing=None
            return super().reset_fixture(request)

    def _visible_offer(self,frame):
        f=super()._visible_offer(frame)
        if self._raw is self._source._current and quote(f,self._raw):
            v=list(f.state.vector)
            if v[1769] not in (2,16) or v[2968] not in (0,2):
                return f
            v[1769]=2
            v[2968:2979]=[2,0,129,7,0,0,0,0,0,0,1]
            self._current=replace(f,state=replace(f.state,vector=tuple(v)))
            return self._current
        return f

    def _wing_page(self,base,v,name,actions):
        # The independent retail grid enumerates each eligible UUID. On a preview
        # its only unknown control is Cancel, exercised by the matched retail run.
        mask=permitted(actions)
        complete=(name in ('WING_REMOVE_GRID','WING_REMOVE_PREVIEW') and
                  tuple(v[16:22])==(2,0,0,0,0,0))
        self._current=replace(base,frame_id=str(uuid4()),state=replace(base.state,vector=tuple(v)),
                page=name,supported_actions=mask,policy_mask=mask if complete else None,
                action_gaps=() if complete else ('wing_optional_controls_not_verified',))
        return self._current

    def _wing_list(self):
        r=self._wing;v=list(r.base.state.vector);n=len(r.positions)
        v[2683:2748]=[2]+[203+i for i in r.positions]+[0]*(64-n)
        if r.selected is None:
            return self._wing_page(r.base,v,'WING_REMOVE_GRID',[choice_action(i) for i in range(n)])
        v[28]=1;v[1769]=0
        for j in range(n):
            v[325+6*j]=int(j==r.selected);v[327+6*j]=0
        return self._wing_page(r.base,v,'WING_REMOVE_PREVIEW',(172,173))

    def _wing_result(self,base,v,phase):
        v[322:706]=[8,0,0,0,0,1]+[0]*378
        v[1769]=1;v[2683:2748]=[2]+[0]*64;v[2968:3114]=[2,phase]+[0]*144
        return self._wing_page(base,v,'WING_PRAYER_CONTINUE' if phase==1 else 'WING_REMOVE_LEAVE',(110,))

    def _wing_commit(self):
        r=self._wing;slot=r.selected;index=r.positions[slot];env=self._source._env;eid=81+slot
        self._current=None
        if not env.is_valid(eid) or not env.step(eid) or env.steps!=r.base.engine_steps+1:
            raise InterfaceMismatch('The current permanent card did not commit exactly once')
        raw,post=self._refresh(r.raw,eid)
        before=r.base.state.vector;v=post.state.vector
        cards=current_deck(self)
        checked_survivors(r.cards,cards,index)
        if self._source._backend.CARD_IDS[r.cards[index][0]-1]=='Parasite':
            hpmax=max(1,before[1]-3);hp=min(before[0],hpmax)
        else:
            hp,hpmax=before[:2]
        if (post.page!='DELEGATED' or v[6]!=5 or v[:6]!=(hp,hpmax,*before[2:6])
                or v[16:22]!=before[16:22] or v[32:112]!=before[32:112]
                or v[22]!=len(cards) or deck(v)!=tuple(c[:2] for c in cards)):
            raise InterfaceMismatch('Different removal result, resources, potions or next room')
        if v[2586]==2 and v[2587:2587+len(cards)]!=tuple(c[2] for c in cards):
            raise InterfaceMismatch('Published permanent attributes differ from the surviving entities')
        out=list(r.offer.state.vector)
        out[:3]=v[:3];out[22]=v[22];out[1763]=v[1763]
        out[706:898]=v[706:898];out[2586:2683]=v[2586:2683];out[3114:3118]=v[3114:3118]
        if before[2586]==2:
            known=before[2587:2587+len(r.cards)]
            values=known[:index]+known[index+1:]
            out[2586:2683]=[2,*values,*([0]*(96-len(values)))]
        if tuple(out[2586:2683])!=v[2586:2683]:
            post=replace(post,state=replace(post.state,vector=v[:2586]+tuple(out[2586:2683])+v[2683:]))
        r.map,r.final_raw=post,raw
        return self._wing_result(post,out,2)

    def step(self,action_id,*,frame_id,action_version):
        with self._lock:
            f=self._current;r=getattr(self,'_wing',None)
            if r is None:
                origin=action_id==110 and self._raw is self._source._current and quote(f,self._raw)
                before=current_deck(self) if origin else None
                after=super().step(action_id,frame_id=frame_id,action_version=action_version)
                if not origin:return after
                old=getattr(self,'_removal',None)
                base=old.base if old and old.kind=='wing' and after.page=='GOLDEN_WING_CONTINUE' else after
                if base.page!='GRID_UNVERIFIED':return after
                v=f.state.vector;w=base.state.vector;raw=self._raw
                if (w[:6]!=(v[0]-7,*v[1:6]) or w[16:24]!=v[16:24] or w[32:322]!=v[32:322]
                        or w[706:898]!=v[706:898] or before!=current_deck(self) or base.engine_steps!=f.engine_steps+1):
                    return after
                pos=candidates(self,base,raw,before)
                if not pos:return after
                self._removal=None
                self._wing=Removal(f,base,raw,before,pos)
                out=list(v);out[:3]=w[:3]
                return self._wing_result(base,out,1)
            if f is None or f.frame_id!=frame_id:raise StaleFrameError('Expected current Golden Wing decision')
            if action_version!=POLICY_VERSION:raise InterfaceMismatch('Expected A193')
            if isinstance(action_id,bool) or not isinstance(action_id,Integral) or not 0<=action_id<ACTION_COUNT or not f.supported_actions[action_id]:
                raise UnverifiedSemanticsError('Unsupported control on current Golden Wing page')
            if r.map is not None:
                if self._raw is not r.final_raw or self._source._current is not r.final_raw or self._source._env.steps!=r.map.engine_steps:
                    raise StaleFrameError('Different map after card removal')
                self._wing=None;self._current=r.map;return self._current
            if self._raw is not r.raw or current_deck(self)!=r.cards or candidates(self,r.base,r.raw,r.cards)!=r.positions:
                raise StaleFrameError('Permanent selection or card metadata changed')
            if f.page=='WING_PRAYER_CONTINUE':return self._wing_list()
            if r.selected is None:r.selected=choice_slot(action_id)
            elif action_id==172:return self._wing_commit()
            else:r.selected=None
            return self._wing_list()


    def _sync(self,frame,proof):
        current=super()._sync(frame,proof)
        version=current.state.state_version.removesuffix(SUFFIX)+VERSION+SUFFIX
        self._current=replace(current,state=replace(current.state,state_version=version))
        return self._current


class WingEngine(WingRemovalMixin,PolicyEngine):
    """Explicit predecessor used for the original 13-frontier replay."""


def make_session(engine=None):
    return ordinary(WingEngine() if engine is None else engine)
