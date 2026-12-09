"""Bind removals to the exact preceding public offer, visible rows and live target positions."""
from dataclasses import dataclass, replace
from numbers import Integral
from uuid import uuid4

from experiments.action193_grid.session import permitted, witness
from experiments.compact_decisions193 import DecisionEngine
from experiments.policy_grid_integration.session import monotone_bind
from experiments.policy_neow_cards.session import require
from silent_env.action193 import ACTION_COUNT, POLICY_VERSION, choice_action, choice_slot
from silent_env.interface import InterfaceMismatch
from silent_env.observation import schema
from silent_env.runtime import StaleFrameError, UnverifiedSemanticsError

ENUM=schema()['enums']
NEOW=ENUM['Event']['NEOW']+1
CLERIC=ENUM['Event']['THE_CLERIC']+1
WING=ENUM['Event']['WING_STATUE']+1
RING=ENUM['RelicId']['RING_OF_THE_SNAKE']+1
CAGE=ENUM['RelicId']['EMPTY_CAGE']+1
CALIPERS=ENUM['RelicId']['CALIPERS']+1


def held(v):
    return tuple((int(v[k]),int(v[k+1])) for k in range(32,112,2) if v[k])

def original_deck(v,backend):
    return [backend.CARD_IDS[int(v[k])-1] for k in range(706,898,2) if v[k]]==(
        ['AscendersBane']+['Strike_G']*5+['Defend_G']*5+['Survivor','Neutralize'])


def source(before, aid, after):
    if after.page!='GRID_UNVERIFIED' or after.done or before.done:
        return None
    v,w=before.state.vector,after.state.vector
    if v[5:8]!=(20,1,0) or w[5:8]!=(20,4,0) or w[26]!=4 or w[28]!=0:
        return None
    if (v[3:6]!=w[3:6] or v[16:23]!=w[16:23] or v[706:898]!=w[706:898]
            or v[22]!=13 or after.engine_steps!=before.engine_steps+1):
        return None
    if before.page=='NEOW_OFFERS' and before.engine_steps==0 and v[:3]==(59,66,99) and v[9]==NEOW and held(v)==((RING,0),) and w[27]==2:
        if aid==112 and v[334:336]==(9,13) and v[337:340]==(0,0,1):
            expected={3:(59,60,99),6:(44,66,99)}.get(v[336])
            if w[:3]==expected and held(w)==held(v):return 'neow'
        if aid==113 and v[340:346]==(9,19,7,0,0,1) and w[:3]==v[:3] and held(w)==((CAGE,0),):return 'cage'
    if (before.page=='DELEGATED' and v[9]==CLERIC and aid==111 and v[328:334]==(8,1,0,0,0,1)
            and w[27]==1 and v[2]>=75 and w[:3]==(v[0],v[1],v[2]-75)
            and held(v)==held(w) and held(w) in (((RING,0),),((RING,0),(CALIPERS,0)))):
        return 'cleric'
    if (before.page=='DELEGATED' and v[9]==WING and aid==110 and v[322:328]==(8,0,0,0,0,1)
            and w[27]==1 and v[0]>7 and w[:3]==(v[0]-7,v[1],v[2]) and held(v)==held(w)==((RING,0),)):
        return 'wing'
    return None


def targets(raw,base,backend,engine):
    live=witness().describe(engine)
    if not live['active'] or live['task']!=4 or live['required']!=base.state.vector[27] or live['selected']!=0:
        return None
    digest=raw.packet_sha256
    if not isinstance(digest,str) or len(digest)!=64 or raw.choice_metadata.get('packet_sha256')!=digest:
        return None
    opts=raw.choice_metadata['choices']
    if not (live['count']==len(live['rows'])==len(opts)==12 and raw.engine_steps==base.engine_steps==live['steps']
            and {i for i,x in enumerate(raw.backend_mask) if x}==set(range(81,93))):
        return None
    v=base.state.vector
    deck=[(int(v[k]),int(v[k+1])) for k in range(706,898,2) if v[k]]
    if not original_deck(v,backend):
        return None
    original=[int(r[2]) for r in live['rows']]
    faces=[(int(r[0])+1,int(r[1])) for r in live['rows']]
    if monotone_bind(deck,faces)!=tuple(original) or tuple(original)!=tuple(range(1,13)):
        return None
    for i,(row,(face,upgrade)) in enumerate(zip(opts,faces,strict=True)):
        if (row['slot']!=i or row['kind_name']!='CARD' or not row['legal'] or row['sim_action']!=81+i
                or row['source_ref']['container']!='gc.info.toSelectCards.public_grid' or row['source_ref']['public_slot']!=i
                or row['card_identity']['native_id']!=backend.CARD_IDS[face-1] or row['parameters'][1]!=upgrade
                or v[322+6*i:328+6*i]!=(1,face,upgrade,0,0,1)):
            return None
    return tuple(original)


@dataclass
class Removal:
    kind:str
    origin:object
    base:object
    raw:object
    positions:tuple
    selected:tuple=()
    final_map:object=None
    final_source:object=None


class RemovalMixin:
    def _visible_offer(self,frame):
        v=frame.state.vector;raw=self._raw
        if (frame.page!='DELEGATED' or v[4:8]!=(1,20,1,0) or v[9] not in (WING,CLERIC)
                or v[22]!=13 or raw is not self._source._current or not original_deck(v,self._source._backend)
                or not raw.packet_sha256 or raw.packet_sha256!=raw.choice_metadata.get('packet_sha256')
                or held(v) not in (((RING,0),),((RING,0),(CALIPERS,0))) or v[1769]!=16):
            return frame
        slots=(0,2) if v[9]==WING else (0,1,2)
        if (tuple(j for j,c in enumerate(raw.choice_metadata['choices']) if c['legal'])!=slots
                or tuple(j for j in range(16) if raw.backend_mask[81+j])!=slots
                or tuple(j for j in range(16) if frame.supported_actions[110+j])!=tuple(range(len(slots)))):
            return frame
        value=list(v)
        if v[9]==WING:
            if any(v[2968:3114]):return frame
            # The disabled Destroy row has no pay-out. Pray publicly states seven HP and one card.
            value[2968:2979]=[2,0,129,7,0,0,0,0,0,0,1]
        else:
            # Only the existing typed quote for an affordable 75-gold purification is in scope.
            if v[2]<75 or v[2968:2970]!=(2,0) or v[2979]!=130 or v[2981]!=75 or v[2987]!=1:return frame
        value[1769]=len(slots)
        self._current=replace(frame,state=replace(frame.state,vector=tuple(value)))
        return self._current

    def reset(self,seed,**kw):
        with self._lock:
            self._removal=None
            return super().reset(seed,**kw)

    def reset_fixture(self,request):
        with self._lock:
            self._removal=None
            return super().reset_fixture(request)

    def _remove_publish(self,parent,v,phase,ids,*,complete=False):
        mask=permitted(ids)
        self._current=replace(parent,frame_id=str(uuid4()),page=phase,state=replace(parent.state,vector=tuple(v)),
            supported_actions=mask,policy_mask=mask if complete else None,
            action_gaps=() if complete else ('other_inputs_not_independently_enumerated',))
        return self._current

    def _remove_grid(self):
        r=self._removal
        v=list(r.base.state.vector)
        pending=r.kind in ('cleric','wing') and bool(r.selected)
        v[28]=len(r.selected)
        v[2683:2748]=[2]+[203+j for j in r.positions]+[0]*(64-len(r.positions))
        for j in range(len(r.positions)):
            v[322+6*j+3]=int(j in r.selected)
            if pending:v[322+6*j+5]=0
        ids=(172,) if pending else [choice_action(j) for j in range(len(r.positions))]
        return self._remove_publish(r.base,v,'REMOVE_CONFIRM' if pending else 'REMOVE_GRID',ids,
                                    complete=r.kind in ('neow','cage') and not any(v[17:22]))

    def _wing_continue(self):
        r=self._removal
        v=list(r.origin.state.vector)
        v[:3]=r.base.state.vector[:3]
        v[322:706]=[8,0,0,0,0,1]+[0]*378
        v[1769]=1;v[2683:2748]=[2]+[0]*64
        v[2968:3114]=[2,1]+[0]*144
        return self._remove_publish(r.base,v,'GOLDEN_WING_CONTINUE',(110,))

    def _remove_commit(self):
        r=self._removal
        raw=r.raw;e=self._source._env
        require(raw is self._raw is self._source._current and targets(raw,r.base,self._source._backend,e)==r.positions,
                'Source no longer describes these physical cards')
        if r.kind=='cleric':
            stack=self._inner.delegate
            origin=stack._grid_origin
            require(origin is not None and origin.name=='The Cleric' and origin.physical==1
                    and origin.vector[:10]==r.origin.state.vector[:10] and not stack._event_pending,
                    'No matching paid Cleric option on the retained event frame')
            # This transaction validates the removed instance and supplies Leave itself.
            # Hand over only this specific prior event before the generic event facade sees the map.
            stack._grid_origin=None
        self._current=None
        for index,slot in enumerate(r.selected):
            live=witness().describe(e)
            require(live['active'] and live['selected']==index and live['required']==len(r.selected)
                    and live['task']==4 and live['steps']==raw.engine_steps,'Underlying removal phase changed')
            matches=[j for j,item in enumerate(live['rows']) if item[2]==r.positions[slot]]
            require(len(matches)==1 and e.is_valid(81+matches[0]),'This instance is outside the live card picker')
            old_step=e.steps
            require(e.step(81+matches[0]) and e.steps==old_step+1,'Physical removal did not advance exactly once')
            raw,parent=self._refresh(raw,81+matches[0])
        old=r.base.state.vector;v=parent.state.vector
        remaining=[(old[k],old[k+1]) for k in range(706,898,2) if old[k] and (k-706)//2 not in {r.positions[j] for j in r.selected}]
        actual=[(v[k],v[k+1]) for k in range(706,898,2) if v[k]]
        require(v[6]==5 and v[:6]==old[:6] and v[16:22]==old[16:22] and v[32:112]==old[32:112]
                and actual==remaining and v[22]==len(remaining),'Different cards, resources or next room after removal')
        r.final_map=parent
        r.final_source=raw
        result=list(old)
        result[6]=1;result[9]=r.origin.state.vector[9];result[26:29]=[0]*3
        result[22]=v[22];result[706:898]=v[706:898];result[1763]=v[1763];result[2586:2683]=v[2586:2683]
        result[1769]=1;result[322:706]=[8,0,0,0,0,1]+[0]*378
        result[2683:2748]=[2]+[0]*64
        result[2968:3114]=[2,2 if r.kind=='wing' else 1]+[0]*144
        return self._remove_publish(parent,result,'REMOVE_LEAVE',(110,))

    def step(self,action_id,*,frame_id,action_version):
        with self._lock:
            before=self._current
            if before is None or frame_id!=before.frame_id:raise StaleFrameError('Expected the current bound decision')
            if action_version!=POLICY_VERSION:raise InterfaceMismatch('Expected A193')
            if (type(action_id) is bool or not isinstance(action_id,Integral) or not 0<=action_id<ACTION_COUNT
                    or not before.supported_actions[action_id]):raise UnverifiedSemanticsError('Unsupported public removal action')
            r=getattr(self,'_removal',None)
            if r is not None:
                if before.page=='REMOVE_LEAVE':
                    require(self._raw is r.final_source is self._source._current and self._source._env.steps==r.final_map.engine_steps,
                            'Held map belongs to another engine frame')
                    self._current=r.final_map;self._removal=None
                    return self._current
                require(self._raw is r.raw is self._source._current and self._source._env.steps==r.base.engine_steps,
                        'Stale permanent deck source')
                if before.page=='GOLDEN_WING_CONTINUE':return self._remove_grid()
                if before.page=='REMOVE_CONFIRM':return self._remove_commit()
                slot=choice_slot(action_id)
                if slot in r.selected:r.selected=tuple(i for i in r.selected if i!=slot)
                else:r.selected=(*r.selected,slot)
                if r.kind in ('neow','cage') and len(r.selected)==2:return self._remove_commit()
                return self._remove_grid()
            after=super().step(action_id,frame_id=frame_id,action_version=action_version)
            kind=source(before,action_id,after)
            if kind is None:return self._visible_offer(after)
            raw=self._raw
            if raw is not self._source._current:return after
            positions=targets(raw,after,self._source._backend,self._source._env)
            if positions is None:return after
            self._removal=Removal(kind,before,after,raw,positions)
            return self._wing_continue() if kind=='wing' else self._remove_grid()


class GridDecisionEngine(RemovalMixin,DecisionEngine):
    """Opt-in backing for compact_decisions193.make_session()."""
