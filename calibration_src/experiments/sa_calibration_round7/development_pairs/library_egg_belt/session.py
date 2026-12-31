"""Bind the original Library generator, the two discard-only potions and the egg/fish acquisition effects."""
from dataclasses import dataclass,replace
from numbers import Integral
from uuid import uuid4

from experiments.wing_removal_640.session import current_deck
from experiments.policy_neow_cards.session import require
from silent_env.runtime import StaleFrameError,UnverifiedSemanticsError
from silent_env.interface import InterfaceMismatch
from ...bonfire_colorless.library import session as library
from ...event_results.session import TYPES,deck,relic_id,relics
from ...shop_range.audit import POT

PAGE=library.PAGE+'_EGG_AND_FISH'
FISH,EGG=relic_id('CERAMIC_FISH'),relic_id('MOLTEN_EGG')
INVENTORY={relic_id(k) for k in ('RING_OF_THE_SNAKE','TINY_CHEST','MATRYOSHKA','AKABEKO','PEN_NIB','CERAMIC_FISH','MOLTEN_EGG','SLAVERS_COLLAR','MEAL_TICKET','SHURIKEN')}
BOTTLES={k for k,n in POT.items() if n in ('GAMBLERS_BREW','FLEX_POTION')}

@dataclass
class Reading:
    offer:object
    page:object
    raw:object
    owned:tuple
    start:tuple
    shown:tuple

def origin(f,raw,a):
    if f is None or f.done or f.page!='DELEGATED' or a!=110 or not raw or raw.engine_steps!=f.engine_steps:return False
    v=f.state.vector;held=set(dict(relics(v)))
    return (v[4:10]==(2,20,1,0,3,library.EVENT['THE_LIBRARY']) and {FISH,EGG}<=held<=INVENTORY
            and int(v[16])==2 and set(v[17:19])<=(BOTTLES|{0}) and not any(v[19:22]) and 0<v[22]<96
            and f.supported_actions[110] and any((b.policy_id,b.simulator_id,b.operation)==(110,81,'choose_event_option') for b in raw.bindings))

def grid(e,f,start):
    raw=e._raw;env=e._source._env;v=f.state.vector
    if (f.page!='GRID_UNVERIFIED' or raw is not e._source._current or raw.engine_steps!=f.engine_steps
        or raw.raw_base[:32]!=v[:32] or raw.raw_base[322:706]!=v[322:706]
        or v[26:29]!=(6,1,0) or raw.choice_metadata['packet_sha256']!=raw.packet_sha256 or len(raw.choice_metadata['choices'])!=20):return None
    drops={105+j for j,x in enumerate(v[17:17+int(v[16])]) if x}
    if set(v[17:22])-(BOTTLES|{0}) or {j for j,on in enumerate(raw.backend_mask) if on}!=set(range(81,101))|{a-30 for a in drops}:return None
    if not all(any((b.policy_id,b.simulator_id,b.operation)==(a,a-30,'fixed') for b in raw.bindings) for a in drops):return None
    phys=library.witness().describe(env)
    if (not phys['active'] or (phys['task'],phys['required'],phys['selected'],phys['steps'])!=(6,1,0,f.engine_steps)
            or len(phys['rows'])!=20 or v[1769]!=20 or any(v[442:706])):return None
    names,rng_end=library.expected(start)
    if library.reader().random_state(env)!=rng_end:return None
    cards=[]
    for j,(wanted,d,obj) in enumerate(zip(names,raw.choice_metadata['choices'],phys['rows'],strict=True)):
        k=322+6*j;cid=int(v[k+1]);up=int(TYPES[str(cid-1)]=='ATTACK');ref=d['source_ref']
        if (not d['described'] or not d['legal'] or (d['slot'],d['sim_action'],d['kind_name'])!=(j,81+j,'CARD')
            or (ref['public_slot'],ref['container'],ref['base_offset'])!=(j,'gc.info.toSelectCards.public_grid',k)
            or d['card_identity']['native_id']!=wanted or e._source._backend.CARD_IDS[cid-1]!=wanted
            or tuple(d['parameters'])!=(cid,up,0,0) or v[k:k+6]!=(1,cid,up,0,0,1) or tuple(obj)!=(cid-1,bool(up),-1)):return None
        cards.append((cid,up))
    return tuple(cards),drops

def present(e,p,controls):
    v=list(p.page.state.vector);v[9]=library.EVENT['THE_LIBRARY']
    mask=tuple(110<=i<130 or i in controls for i in range(len(p.page.supported_actions)))
    e._current=replace(p.page,frame_id=str(uuid4()),page=PAGE,state=replace(p.page.state,vector=tuple(v)),
                       supported_actions=mask,policy_mask=mask,action_gaps=())
    return e._current

def settle(e,p,j):
    env=e._source._env;raw=p.raw;old=p.page.state.vector;aid=81+j
    require(env.is_valid(aid) and env.step(aid) and env.steps==raw.engine_steps+1,'Library failed to obtain displayed book')
    final,mapped=e._refresh(raw,aid);v=mapped.state.vector
    expected=p.owned+((*p.shown[j],0,False),)
    require(mapped.page=='DELEGATED' and v[6]==5 and v[:6]==(*old[:2],old[2]+9,*old[3:6]) and v[10:22]==old[10:22]
            and v[22]==len(expected) and v[23:26]==old[23:26] and v[32:322]==old[32:322] and current_deck(e)==expected
            and deck(v)==tuple(c[:2] for c in expected) and library.reader().random_state(env)==library.expected(p.start)[1],
            'Library did not add the chosen face, upgrade and Ceramic Fish gold exactly once')
    e._library_egg_position=None
    picker=e._r7_picker=library.Picker(6,'THE_LIBRARY',p.offer,p.page,raw,p.owned,(),(),mapped=mapped,final_raw=final)
    return e._r7_grid_result(picker)

def discard(e,p,aid):
    raw=p.raw;env=e._source._env;idx=aid-105;eid=75+idx;before=raw.raw_base
    require(env.is_valid(eid) and env.step(eid) and env.steps==raw.engine_steps+1,'Library discard did not advance')
    new,page=e._refresh(raw,eid)
    expected=list(before);expected[17+idx]=0
    binding=grid(e,page,p.start)
    require(tuple(expected)==new.raw_base and current_deck(e)==p.owned and binding and binding[0]==p.shown,'Discard changed the book list or assets')
    p.raw,p.page=new,page
    return present(e,p,binding[1])

def install(e):
    if getattr(e,'_r7_egg_library_installed',False):return e
    prev=e.step
    def advance(a,*,frame_id,action_version):
        with e._lock:
            f=e._current;raw=e._raw
            if f is not None and f.page==PAGE:
                p=e._library_egg_position
                if not p or f.frame_id!=frame_id or raw is not p.raw or raw is not e._source._current or e._source._env.steps!=raw.engine_steps:raise StaleFrameError('Expired Library books')
                if action_version!=f.action_version:raise InterfaceMismatch('Library action layout changed')
                if isinstance(a,bool) or not isinstance(a,Integral) or not 0<=a<len(f.supported_actions) or not f.supported_actions[a]:raise UnverifiedSemanticsError('Choose a shown book or discard a held potion')
                binding=grid(e,p.page,p.start)
                require(current_deck(e)==p.owned and binding and binding[0]==p.shown,'Book identity changed')
                return discard(e,p,a) if 105<=a<110 else settle(e,p,a-110)
            hit=raw is e._source._current and origin(f,raw,a)
            if hit:start=library.reader().random_state(e._source._env);owned=current_deck(e)
            result=prev(a,frame_id=frame_id,action_version=action_version)
            if not hit:return result
            prior=f.state.vector;v=result.state.vector
            if result.engine_steps!=f.engine_steps+1 or prior[:6]!=v[:6] or prior[10:26]!=v[10:26] or prior[32:322]!=v[32:322] or current_deck(e)!=owned:return result
            found=grid(e,result,start)
            if not found:return result
            p=e._library_egg_position=Reading(f,result,e._raw,owned,start,found[0])
            return present(e,p,found[1])
    e.step=advance;e._r7_egg_library_installed=True
    return e
