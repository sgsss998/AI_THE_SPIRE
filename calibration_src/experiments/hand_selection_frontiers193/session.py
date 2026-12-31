"""Source-bound single permanent transformation. Pick and cancel are UI only. Confirm runs the engine."""
from dataclasses import dataclass,replace
from numbers import Integral
from uuid import uuid4
from experiments.action193_grid.session import permitted,witness
from experiments.permanent_grid193.session import bound,deck
from experiments.public_hand_fees.session import SUFFIX
from silent_env.action193 import ACTION_COUNT,POLICY_VERSION,choice_action,choice_slot
from silent_env.interface import InterfaceMismatch
from silent_env.observation import schema
from silent_env.runtime import StaleFrameError,UnverifiedSemanticsError

FEATURE='+single-permanent-transform-v1'
GAP='single_transform_optional_controls_unverified'
EVENT=schema()['enums']['Event'];RELIC=schema()['enums']['RelicId']
SAFE_RELICS={RELIC[x]+1 for x in ('RING_OF_THE_SNAKE','NUNCHAKU','COFFEE_DRIPPER','HOVERING_KITE')}
BASIC={'Strike_G','Defend_G','Neutralize','Survivor'}
KNOWN_END={'NEOW','LIVING_WALL','TRANSMORGRIFIER'}  # Extended only where the real post-confirm timing has been verified.

def origin(frame,raw,a):
    if not bound(raw) or frame.done or frame.engine_steps!=raw.engine_steps:return None
    v=frame.state.vector
    if (v[4:8]!=(1,20,1,0) or any(x and x not in SAFE_RELICS for x in v[32:112:2])
            or v[6:10]!=raw.raw_base[6:10] or v[706:898]!=raw.raw_base[706:898]):return None
    if frame.page=='NEOW_OFFERS' and v[:6]==(59,66,99,0,1,20) and a==110 and v[9]==EVENT['NEOW']+1 and v[322:328]==(9,5,2,0,0,1):
        expected=0;label='NEOW'
    elif frame.page=='DELEGATED' and v[3]>0 and v[8]==3 and (v[9],a) in ((EVENT['LIVING_WALL']+1,111),(EVENT['TRANSMORGRIFIER']+1,110)):
        expected=a-110;label='LIVING_WALL' if a==111 else 'TRANSMORGRIFIER'
        idx=322+6*expected
        if v[idx:idx+6]!=(8,expected,0,0,0,1):return None
    else:return None
    matches=[b for b in raw.bindings if b.policy_id==a]
    if len(matches)!=1 or (matches[0].simulator_id,matches[0].choice_row,matches[0].operation)!=(81+expected,expected,'choose_event_option'):return None
    return label

def positions(raw,frame,eng):
    v=frame.state.vector;cards=deck(v);actual=witness().describe(eng._source._env)
    if (not bound(raw) or raw is not eng._source._current or raw.engine_steps!=frame.engine_steps or raw.raw_base[706:898]!=v[706:898]
        or frame.page!='GRID_UNVERIFIED' or v[6:8]!=(4,0) or v[26:29]!=(1,1,0) or len(cards)!=v[22]
        or actual['steps']!=raw.engine_steps or not actual['active'] or (actual['task'],actual['required'],actual['selected'])!=(1,1,0)):return None
    names=eng._source._backend.CARD_IDS
    if not cards or names[cards[0][0]-1]!='AscendersBane' or any(v[2587:2683]):return None
    physical=tuple(range(1,len(cards)))
    opts=raw.choice_metadata['choices']
    if not 1<=len(physical)<=64 or len(opts)!=actual['count'] or len(physical)!=len(opts) or v[1769]!=len(opts):return None
    if set(i for i,x in enumerate(raw.backend_mask) if x and i>=81)!=set(range(81,81+len(opts))):return None
    for j,(pos,opt,row) in enumerate(zip(physical,opts,actual['rows'],strict=True)):
        c,u=cards[pos]
        if (tuple(row)!=(c-1,bool(u),pos) or u not in (0,1) or v[322+6*j:328+6*j]!=(1,c,u,0,0,1) or
                opt['slot']!=j or opt['sim_action']!=81+j or not opt['described'] or not opt['legal'] or opt['kind_name']!='CARD' or
                opt['source_ref']['container']!='gc.info.toSelectCards.public_grid' or opt['source_ref']['public_slot']!=j or
                opt['card_identity']['native_id']!=names[c-1] or opt['parameters'][:2]!=(c,u)):return None
    return physical

@dataclass
class Pick:
    label:str
    source:object
    raw:object
    base:object
    rows:tuple
    permitted_rows:tuple
    selected:int|None=None
    settled:object=None
    final_raw:object=None

class SingleTransformMixin:
    def reset(self,seed,**kw):
        with self._lock:
            self._single=None;return super().reset(seed,**kw)
    def reset_fixture(self,request):
        with self._lock:
            self._single=None;return super().reset_fixture(request)
    def _single_show(self,base,vector,page,ids):
        st=replace(base.state,vector=tuple(vector),state_version=base.state.state_version.removesuffix(SUFFIX)+FEATURE+SUFFIX)
        self._current=replace(base,frame_id=str(uuid4()),page=page,state=st,supported_actions=permitted(ids),policy_mask=None,action_gaps=(GAP,))
        return self._current
    def _picker(self):
        x=self._single;v=list(x.base.state.vector);n=len(x.rows)
        v[2683:2748]=[2]+[203+i for i in x.rows]+[0]*(64-n)
        if x.selected is None:return self._single_show(x.base,v,'SINGLE_TRANSFORM_GRID',[choice_action(i) for i in x.permitted_rows])
        v[28]=1;v[1769]=0
        for i in range(n):v[325+6*i]=int(i==x.selected);v[327+6*i]=0
        return self._single_show(x.base,v,'SINGLE_TRANSFORM_PREVIEW',([172,173] if x.label in KNOWN_END else [173]))
    def _single_commit(self):
        x=self._single;idx=x.selected;eid=81+idx;env=self._source._env
        self._current=None
        if not env.is_valid(eid) or not env.step(eid) or env.steps!=x.base.engine_steps+1:raise InterfaceMismatch('Current transform did not execute exactly once')
        raw,post=self._refresh(x.raw,eid);old=x.base.state.vector;w=post.state.vector;selected=x.rows[idx];left=list(deck(old));removed,_=left.pop(selected)
        result=deck(w)
        if (post.page!='DELEGATED' or w[6]!=5 or w[:6]!=old[:6] or w[16:24]!=old[16:24] or w[32:112]!=old[32:112]
            or len(result)!=len(left)+1 or result[:-1]!=tuple(left) or result[-1][0]==removed or result[-1][1]!=0 or any(w[2587:2683])):
            raise InterfaceMismatch('Result does not match removed occurrence, resources, upgrade, and replacement')
        x.settled=post;x.final_raw=raw
        # Neow leaves before the obtain effect. Both original Act I events have obtained the card by their first Leave.
        visible=left if x.label=='NEOW' else result
        v=list(x.source.state.vector);v[22]=v[1763]=len(visible)
        v[706:898]=[z for c in visible for z in c]+[0]*(192-2*len(visible))
        v[26:29]=[0,0,0];v[322:706]=[8,0,0,0,0,1]+[0]*378;v[1769]=1
        v[2683:2748]=[2]+[0]*64;v[2968:3114]=[2,1]+[0]*144
        return self._single_show(post,v,'SINGLE_TRANSFORM_LEAVE',(110,))
    def step(self,action_id,*,frame_id,action_version):
        with self._lock:
            f=self._current;x=getattr(self,'_single',None)
            if x is None:
                label=origin(f,self._raw,action_id) if f is not None and self._raw is self._source._current else None
                out=super().step(action_id,frame_id=frame_id,action_version=action_version)
                if not label or out.page!='GRID_UNVERIFIED':return out
                rows=positions(self._raw,out,self)
                if rows is None or out.engine_steps!=f.engine_steps+1 or f.state.vector[:6]!=out.state.vector[:6] or f.state.vector[706:898]!=out.state.vector[706:898]:return out
                old=deck(out.state.vector);allowed=tuple(i for i,pos in enumerate(rows) if self._source._backend.CARD_IDS[old[pos][0]-1] in BASIC)
                if not allowed:return out
                self._single=Pick(label,f,self._raw,out,rows,allowed);return self._picker()
            if f is None or f.frame_id!=frame_id:raise StaleFrameError('Expected current transform decision')
            if action_version!=POLICY_VERSION:raise InterfaceMismatch('Expected A193')
            if isinstance(action_id,bool) or not isinstance(action_id,Integral) or not 0<=action_id<ACTION_COUNT or not f.supported_actions[action_id]:
                raise UnverifiedSemanticsError('Action unavailable for current transform')
            if x.settled is not None:
                if self._raw is not x.final_raw or self._source._current is not x.final_raw or self._source._env.steps!=x.settled.engine_steps:
                    raise StaleFrameError('Replacement belongs to a different downstream map')
                self._single=None;self._current=x.settled;return self._current
            if self._raw is not x.raw or positions(x.raw,x.base,self)!=x.rows:raise StaleFrameError('Permanent occurrences changed')
            if x.selected is not None and action_id==172:return self._single_commit()
            x.selected=None if action_id==173 else choice_slot(action_id)
            return self._picker()
