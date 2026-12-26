"""Restore both conversations and bind the sacrifice, preview and discard buttons to this living shrine."""
from functools import lru_cache
from numbers import Integral
from pathlib import Path
from tempfile import TemporaryDirectory
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ...death_family.thief_rewards.observation.build import build
from ...shop_range.audit import POT
from ..bonfire_spirits import session as old
from ..event_deck_selection import session as cards
grid=old.grids
shrine=old.shrine
TYPES={'EXPLOSIVE_POTION','FIRE_POTION','WEAK_POTION'}
@lru_cache
def probe():
    with TemporaryDirectory() as tmp:return build(tmp,Path(__file__).with_name('bonfire_origin.cpp'),'_r7_occupied_bonfire_origin')

def origin(e,f,a):
    raw=e._raw
    if not (f and f.page=='DELEGATED' and not f.done and isinstance(a,Integral) and not isinstance(a,bool) and 110<=a<117 and f.supported_actions[a]
            and raw is e._source._current and grid.bound(raw) and raw.engine_steps==f.engine_steps):return False
    v=f.state.vector;belt=[POT.get(w) for w in v[17:22] if w]
    return bool(belt and all(x in TYPES for x in belt) and v[4] in (1,2,3) and v[5:8]==(20,5,0) and
                not set(v[32:112:2]).intersection(shrine.HEALING) and
                len([b for b in raw.bindings if b.policy_id==a and b.operation=='choose_map_node' and raw.backend_mask[b.simulator_id]])==1)

def positions(e,f,raw,deck,task):
    if not (task==8 and f.page=='GRID_UNVERIFIED' and raw is e._source._current and grid.bound(raw) and f.engine_steps==raw.engine_steps and probe().matches(e._source._env,raw.engine_steps)):return ()
    v=f.state.vector
    if v[6:9]!=(4,0,3) or v[26:29]!=(8,1,0) or tuple(raw.raw_base[706:898])!=v[706:898] or len(deck)!=v[22] or grid.deck(v)!=tuple(c[:2] for c in deck):return ()
    refs=cards.references(f,e).state.vector[3115:3118]
    if {i for i,c in enumerate(deck) if c[3]}!={int(r)-1 for r in refs if r} or any(bool(x)!=(rid in v[32:112:2]) for rid,x in zip(cards.BOTTLES,refs)):return ()
    names=e._source._backend.CARD_IDS;held=set(v[32:112:2])
    slots=tuple(i for i,c in enumerate(deck) if not c[3] and names[c[0]-1] not in old.NEVER_REMOVE)
    for i in slots:
        tier=shrine.TIERS.get(names[deck[i][0]-1])
        if not tier or (tier=='curse' and held&{shrine.DOLL,shrine.CIRCLET}):return ()
    facts=grid.witness().describe(e._source._env);wire=raw.choice_metadata['choices']
    occupied={75+j for j,x in enumerate(v[17:22]) if x}
    if (not 0<len(slots)<=60 or not facts['active'] or (facts['task'],facts['required'],facts['selected'],facts['steps'])!=(8,1,0,f.engine_steps)
            or not len(slots)==len(wire)==facts['count']==len(facts['rows'])==v[1769]
            or {i for i,m in enumerate(raw.backend_mask) if m}!=occupied|set(range(81,81+len(slots)))):return ()
    for j,(pos,row,logged) in enumerate(zip(slots,wire,facts['rows'],strict=True)):
        cid,up=deck[pos][:2];ref=row['source_ref']
        if (tuple(logged)!=(cid-1,bool(up),pos) or not row['described'] or not row['legal'] or row['kind_name']!='CARD'
                or (row['slot'],row['sim_action'])!=(j,81+j) or tuple(row['parameters'][:2])!=(cid,up)
                or row['card_identity']['native_id']!=names[cid-1] or (ref['container'],ref['public_slot'])!=('gc.info.toSelectCards.public_grid',j)
                or v[322+6*j:328+6*j]!=(1,cid,up,0,0,1)):return ()
    return slots

card_step=bind(grid.SingleGridMixin.step,positions=positions)
discard=bind(grid.SingleGridMixin._r7_grid_discard,positions=positions)

def install(e):
    if getattr(e,'_bonfire_with_discard',False):return e
    previous=e.step;active=None
    def advance(a,*,frame_id,action_version):
        nonlocal active
        with e._lock:
            f=e._current
            if active is not None and active is e._r7_picker:
                p=active;raw=p.final_raw if p.mapped is not None else p.raw
                if not f or f.frame_id!=frame_id or raw is not e._raw or raw is not e._source._current or e._source._env.steps!=raw.engine_steps:raise old.StaleFrameError('Expired sacrifice')
                if f.action_version!=action_version:raise old.InterfaceMismatch('Different shrine action version')
                if not isinstance(a,Integral) or isinstance(a,bool) or not 0<=a<len(f.supported_actions) or not f.supported_actions[a]:raise old.UnverifiedSemanticsError('Unavailable sacrifice input')
                intro=f.page in (shrine.INTRO,shrine.ACCEPT)
                if 105<=a<110:
                    new=discard(e,p,a)
                    return e._shrine_offer(p,f.page[len(grid.PREFIX):]) if intro else new
                if intro:return e._shrine_offer(p,'SHRINE_ACCEPT') if f.page==shrine.INTRO else e._r7_grid_list(p)
                out=card_step(e,a,frame_id=frame_id,action_version=action_version)
                if e._r7_picker is None:active=None
                return out
            matched=origin(e,f,a);deck=cards.current_deck(e) if matched else ()
            out=previous(a,frame_id=frame_id,action_version=action_version)
            if not matched or out.page!='GRID_UNVERIFIED':return out
            v,w=f.state.vector,out.state.vector
            if (w[3]!=v[3]+1 or w[:3]!=v[:3] or w[4:6]!=v[4:6] or w[16:26]!=v[16:26] or w[32:112]!=v[32:112] or cards.current_deck(e)!=deck or out.engine_steps!=f.engine_steps+1):return out
            seq=positions(e,out,e._raw,deck,8)
            if not seq:return out
            active=e._r7_picker=grid.Picker(8,'BONFIRE_SPIRITS',out,out,e._raw,deck,seq,tuple(range(len(seq))))
            return e._shrine_offer(active,'SHRINE_INTRO')
    e.step=advance;e._bonfire_with_discard=True;return e

def project(f,e):return f
