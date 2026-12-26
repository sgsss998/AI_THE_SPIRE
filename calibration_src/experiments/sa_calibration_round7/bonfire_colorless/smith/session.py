"""Physical Smith choices on later floors and the exact starting-hand (bottled) occurrence."""
from numbers import Integral
from experiments.action193_grid.session import witness
from experiments.policy_neow_cards.session import require
from experiments.reward_mask_parity193.session import POTION_IDS,OUTSIDE
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from experiments.wing_removal_640.session import BOTTLES,current_deck
from silent_env.interface import InterfaceMismatch
from silent_env.runtime import StaleFrameError,UnverifiedSemanticsError
from ...linked_loot.bottle import project as flame_reference
from ...grids.session import Picker,SingleGridMixin,PREFIX,UPGRADE,KNOWN_CARDS

def clicked(f,raw,a):
    if not f or f.done or f.page!='DELEGATED' or a!=111 or not raw or f.engine_steps!=raw.engine_steps:return False
    v=f.state.vector
    return (v[4] in (1,2,3) and (v[4]>1 or set(BOTTLES).intersection(v[32:112:2])) and v[5:10]==(20,7,0,2,0) and f.supported_actions[111]
        and v[328:334]==(10,1,0,0,0,1) and v[6:10]==raw.raw_base[6:10]
        and not any(n not in POTION_IDS-OUTSIDE for n in v[17:22] if n)
        and any((b.policy_id,b.simulator_id,b.choice_row,b.operation)==(111,82,1,'choose_rest_option') for b in raw.bindings))

def positions(e,f,raw,cards,task):
    if (task!=3 or f.page!='GRID_UNVERIFIED' or raw is not e._source._current or f.engine_steps!=raw.engine_steps
        or f.state.vector[6:9]!=(4,0,2) or f.state.vector[26:29]!=(3,1,0) or raw.packet_sha256!=raw.choice_metadata['packet_sha256']):
        return None
    v=flame_reference(f,e).state.vector;names=e._source._backend.CARD_IDS
    if (len(cards)!=v[22] or tuple(tuple(v[706+2*i:708+2*i]) for i in range(len(cards)))!=tuple(c[:2] for c in cards)
        or (v[2586]==2 and v[2587:2587+len(cards)]!=tuple(c[2] for c in cards)) or v[3114]!=2):
        return None
    refs=v[3115:3118]
    if ({j for j,c in enumerate(cards) if c[3]}!={int(ref)-1 for ref in refs if ref} or
        any(bool(ref)!=(rid in v[32:112:2]) for rid,ref in zip(BOTTLES,refs))):
        return None
    if any(names[c[0]-1] not in KNOWN_CARDS or c[1] not in (0,1) for c in cards):return None
    slots=tuple(i for i,c in enumerate(cards) if not c[1] and names[c[0]-1] in UPGRADE)
    view=witness().describe(e._source._env)
    details=raw.choice_metadata['choices']
    if (not 1<=len(slots)<=64 or not view['active'] or view['steps']!=f.engine_steps
        or (view['task'],view['required'],view['selected'])!=(3,1,0) or not len(slots)==len(details)==len(view['rows'])==v[1769]
        or {i for i,on in enumerate(raw.backend_mask) if on and i>=81}!=set(range(81,81+len(slots)))):
        return None
    for j,(pos,d,physical) in enumerate(zip(slots,details,view['rows'],strict=True)):
        cid=cards[pos][0];offset=322+j*6;link=d['source_ref']
        if (tuple(physical)!=(cid-1,False,pos) or d['card_identity']['native_id']!=names[cid-1] or not d['legal'] or not d['described']
            or (d['slot'],d['sim_action'],d['kind_name'])!=(j,81+j,'CARD') or tuple(d['parameters'][:2])!=(cid,0)
            or (link['container'],link['public_slot'])!=('gc.info.toSelectCards.public_grid',j) or v[offset:offset+6]!=(1,cid,0,0,0,1)):
            return None
    return slots

checked_step=_local_dependencies(SingleGridMixin.step,positions=positions)
checked_drop=_local_dependencies(SingleGridMixin._r7_grid_discard,positions=positions)

def install(e):
    prior=e.step
    def advance(a,*,frame_id,action_version):
        with e._lock:
            f=e._current;p=getattr(e,'_late_smith',None)
            if p and p is e._r7_picker and f is not None and f.page in (PREFIX+'GRID',PREFIX+'PREVIEW',PREFIX+'LEAVE'):
                raw=p.raw if p.mapped is None else p.final_raw
                if f.frame_id!=frame_id or raw is not e._raw or raw is not e._source._current or raw.engine_steps!=f.engine_steps:raise StaleFrameError('Expired smith screen')
                if f.action_version!=action_version:raise InterfaceMismatch('Wrong smith action version')
                if not isinstance(a,Integral) or isinstance(a,bool) or not 0<=a<len(f.supported_actions) or not f.supported_actions[a]:raise UnverifiedSemanticsError('Unavailable campfire control')
                if p.selected is None and p.mapped is None and a==173:
                    result=e._return_inventory_fire(p);e._late_smith=None
                    return result
                if 105<=a<110:
                    if p.mapped is None:
                        shadow=e._inventory_shadow;eid=75+a-105
                        require(shadow.is_valid(eid) and shadow.step(eid),'Campfire lost the chosen bottle')
                    return checked_drop(e,p,a)
                result=checked_step(e,a,frame_id=frame_id,action_version=action_version)
                if p.mapped is not None and e._r7_picker is None:e._late_smith=None
                if p.mapped is not None and flame_reference(p.mapped,e).state.vector[3114:3118]!=p.bottle_refs:
                    raise InterfaceMismatch('A smith upgrade moved a bottled card')
                return result
            event=(e._raw is e._source._current and clicked(f,e._raw,a))
            if event:
                cards=current_deck(e);shadow=e._source._env.clone()
            out=prior(a,frame_id=frame_id,action_version=action_version)
            if not event or out.page!='GRID_UNVERIFIED':return out
            w=out.state.vector;v=f.state.vector
            if w[:6]!=v[:6] or w[16:26]!=v[16:26] or w[32:322]!=v[32:322] or current_deck(e)!=cards:return out
            slots=positions(e,out,e._raw,cards,3)
            if not slots:return out
            p=e._late_smith=e._r7_picker=Picker(3,'REST',f,out,e._raw,cards,slots,tuple(range(len(slots))))
            p.bottle_refs=flame_reference(out,e).state.vector[3114:3118]
            e._inventory_fire,e._inventory_shadow=f,shadow
            return e._r7_grid_list(p)
    e.step=advance
    return e
