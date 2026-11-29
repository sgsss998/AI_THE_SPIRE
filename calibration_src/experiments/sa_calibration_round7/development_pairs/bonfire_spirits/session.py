"""Bind each removable, unbottled permanent card at the Bonfire Spirits shrine."""
from numbers import Integral
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from experiments.wing_removal_640.session import NEVER_REMOVE,current_deck,BOTTLES
from silent_env.action193 import choice_action
from silent_env.interface import InterfaceMismatch
from silent_env.runtime import StaleFrameError,UnverifiedSemanticsError
from ...opening_edges.shrine import session as shrine
from ...grids import session as grids
from ..discovery_boundaries.smith import references

def map_choice(frame,raw,a):
    if not frame or not isinstance(a,Integral) or isinstance(a,bool) or not 110<=a<117:return False
    v=frame.state.vector
    return (frame.page=='DELEGATED' and not frame.done and raw is not None and raw.engine_steps==frame.engine_steps and
            v[4] in (1,2,3) and v[5:8]==(20,5,0) and not any(v[17:22]) and not set(v[32:112:2]).intersection(shrine.HEALING) and
            frame.supported_actions[a] and any(b.policy_id==a and b.operation=='choose_map_node' for b in raw.bindings))

def positions(e,frame,raw,cards,task):
    v=frame.state.vector
    if (task!=8 or frame.page!='GRID_UNVERIFIED' or raw is not e._source._current or not grids.bound(raw)
            or v[6:9]!=(4,0,3) or v[26:29]!=(8,1,0) or raw.engine_steps!=frame.engine_steps
            or raw.raw_base[706:898]!=v[706:898] or len(cards)!=v[22] or grids.deck(v)!=tuple(c[:2] for c in cards)):
        return None
    refs=references(frame,e).state.vector[3115:3118]
    if {i for i,c in enumerate(cards) if c[3]}!={int(r)-1 for r in refs if r}:return None
    if any(bool(ref)!=(rid in v[32:112:2]) for rid,ref in zip(BOTTLES,refs)):return None
    names=e._source._backend.CARD_IDS
    slots=tuple(i for i,(cid,_,_,bottled) in enumerate(cards) if not bottled and names[cid-1] not in NEVER_REMOVE)
    held=set(v[32:112:2])
    for i in slots:
        name=names[cards[i][0]-1]
        tier=shrine.TIERS.get(name)
        if not tier or (tier=='curse' and held&{shrine.DOLL,shrine.CIRCLET}):return None
    physical=grids.witness().describe(e._source._env)
    rows=raw.choice_metadata['choices']
    if (not 1<=len(slots)<=64 or not physical['active'] or physical['steps']!=frame.engine_steps or
            (physical['task'],physical['required'],physical['selected'])!=(8,1,0) or
            not len(slots)==len(rows)==physical['count']==len(physical['rows'])==v[1769] or
            {i for i,ok in enumerate(raw.backend_mask) if ok}!=set(range(81,81+len(slots)))):return None
    for j,(i,d,p) in enumerate(zip(slots,rows,physical['rows'],strict=True)):
        cid,up=cards[i][:2];ref=d['source_ref']
        if (tuple(p)!=(cid-1,bool(up),i) or not d['described'] or not d['legal'] or
                (d['slot'],d['sim_action'],d['kind_name'])!=(j,81+j,'CARD') or tuple(d['parameters'][:2])!=(cid,up) or
                d['card_identity']['native_id']!=names[cid-1] or
                (ref['container'],ref['public_slot'])!=('gc.info.toSelectCards.public_grid',j) or
                v[322+6*j:328+6*j]!=(1,cid,up,0,0,1)):return None
    return slots

step_grid=_local_dependencies(grids.SingleGridMixin.step,positions=positions)

def install(e):
    previous=e.step;active=None
    def advance(a,*,frame_id,action_version):
        nonlocal active
        with e._lock:
            f=e._current
            if active is not None and e._r7_picker is active:
                p=active;raw=p.raw if p.mapped is None else p.final_raw
                if not f or f.frame_id!=frame_id or raw is not e._raw or raw is not e._source._current:raise StaleFrameError('Expired Bonfire offering')
                if f.action_version!=action_version:raise InterfaceMismatch('Unexpected Bonfire version')
                if not isinstance(a,Integral) or isinstance(a,bool) or not 0<=a<len(f.supported_actions) or not f.supported_actions[a]:raise UnverifiedSemanticsError('Unavailable Bonfire control')
                if f.page==shrine.INTRO:return e._shrine_offer(p,'SHRINE_ACCEPT')
                if f.page==shrine.ACCEPT:return e._r7_grid_list(p)
                out=step_grid(e,a,frame_id=frame_id,action_version=action_version)
                if e._r7_picker is None:active=None
                return out
            initial=e._raw is e._source._current and map_choice(f,e._raw,a)
            cards=current_deck(e) if initial else None
            following=previous(a,frame_id=frame_id,action_version=action_version)
            if not initial or following.page!='GRID_UNVERIFIED':return following
            v,w=f.state.vector,following.state.vector
            if (w[3]!=v[3]+1 or w[:3]!=v[:3] or w[4:6]!=v[4:6] or w[16:26]!=v[16:26] or
                    w[32:112]!=v[32:112] or current_deck(e)!=cards or following.engine_steps!=f.engine_steps+1):return following
            slots=positions(e,following,e._raw,cards,8)
            if not slots:return following
            p=grids.Picker(8,'BONFIRE_SPIRITS',following,following,e._raw,cards,slots,tuple(range(len(slots))))
            active=e._r7_picker=p
            return e._shrine_offer(p,'SHRINE_INTRO')
    e.step=advance
    return e
