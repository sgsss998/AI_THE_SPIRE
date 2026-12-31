"""Astrolabe accepts every displayed transformable occurrence, including a bottled attack; preserve the click order."""
from dataclasses import replace
from numbers import Integral
from uuid import uuid4
from ..event_deck_selection import session as cards
from ...boss_victory import astrolabe as old
from ...shop_range.audit import POT
from ...deep_events.augmenter.session import Sequence
POOLS=cards.POOLS
BASIC={'Strike_G','Defend_G','Neutralize','Survivor'}
KNOWN=BASIC.union(*POOLS.values(),old.NEVER_REMOVE)
PAGE=old.PAGE

def expected(names,rng):
    stream=Sequence(rng);new=[]
    for name in names:
        pool=next((group for group in POOLS.values() if name in group),POOLS['green'] if name in BASIC else None)
        if pool is None:raise ValueError('Card source outside the reviewed Astrolabe pools')
        candidates=[k for k in pool if k!=name]
        new.append((candidates[stream.integer(len(candidates))],int(pool is not POOLS['curse'])))
    return new,stream.state()

def opened(e,b,f,a):
    if not (b and b.page==old.PICKER and 110<=a<=112 and b.supported_actions[a] and f.page=='GRID_UNVERIFIED'):return None
    v,w=b.state.vector,f.state.vector;offset=322+6*(a-110);raw=e._raw
    if (v[offset:offset+2]!=(2,old.ASTROLABE) or w[6:10]!=(4,0,8,0) or w[26:29]!=(2,3,0) or v[:6]!=w[:6]
            or v[16:23]!=w[16:23] or v[706:898]!=w[706:898] or old.ACQUIRE.intersection(w[32:112:2])
            or raw is not e._source._current or not old.bound(raw) or f.engine_steps!=raw.engine_steps):return None
    deck=cards.current_deck(e);names=e._source._backend.CARD_IDS
    if any(names[c[0]-1] not in KNOWN or c[2] or c[1] not in (0,1) for c in deck):return None
    refs=cards.references(f,e).state.vector[3115:3118];held=set(w[32:112:2])
    if {i for i,c in enumerate(deck) if c[3]}!={int(r)-1 for r in refs if r} or any(bool(r)!=(b in held) for b,r in zip(cards.BOTTLES,refs)):return None
    if any(refs[1:]):return None
    pos=tuple(i for i,c in enumerate(deck) if names[c[0]-1] not in old.NEVER_REMOVE)
    if not 3<len(pos)<=60:return None
    if any(names[deck[i][0]-1] in POOLS['curse'] for i in pos) and (cards.DOLL in held or cards.CHARM in held):return None
    belt={105+j for j,x in enumerate(w[17:22]) if x}
    if any(POT.get(x)!='CUNNING_POTION' for x in w[17:22] if x):return None
    if {j for j,x in enumerate(raw.backend_mask) if x}!=set(range(81,81+len(pos)))|{a-30 for a in belt}:return None
    facts=old.witness().describe(e._source._env);wire=raw.choice_metadata['choices']
    if (not facts['active'] or (facts['steps'],facts['task'],facts['selected'],facts['required'])!=(f.engine_steps,2,0,3)
            or not facts['count']==len(wire)==len(pos) or len(facts['rows'])!=len(pos)):return None
    for j,(idx,x,src) in enumerate(zip(pos,facts['rows'],wire,strict=True)):
        cid,up=deck[idx][:2];ref=src['source_ref']
        if (tuple(x)!=(cid-1,bool(up),idx) or not src['described'] or not src['legal'] or
            (src['slot'],src['sim_action'],src['kind_name'])!=(j,81+j,'CARD') or tuple(src['parameters'][:2])!=(cid,up)
            or src['card_identity']['native_id']!=names[cid-1] or (ref['container'],ref['public_slot'])!=('gc.info.toSelectCards.public_grid',j)
            or w[322+6*j:328+6*j]!=(1,cid,up,0,0,1)):return None
    g=old.Grid(f,raw,deck,pos);g.rng=cards.effects.reader().streams(e._source._env)[1]
    return g

def show(e,g):
    v=list(g.frame.state.vector);v[28]=len(g.selected);n=len(g.positions)
    v[2683:2748]=[2,*[203+i for i in g.positions],*([0]*(64-n))]
    for j,pos in enumerate(g.positions):
        v[325+6*j]=int(pos in g.selected)
        v[326+6*j]=1+g.selected.index(pos) if pos in g.selected else 0
    allowed={110+j for j in range(n)}
    for j,x in enumerate(v[17:22]):
        if x:
            old.require(POT.get(x)=='CUNNING_POTION' and g.raw.backend_mask[75+j] and any(b.policy_id==105+j and b.simulator_id==75+j for b in g.raw.bindings),'Unverified Astrolabe potion control')
            allowed.add(105+j)
    mask=tuple(j in allowed for j in range(len(g.frame.supported_actions)))
    g.public=e._current=replace(g.frame,page=PAGE,frame_id=str(uuid4()),state=replace(g.frame.state,vector=tuple(v)),supported_actions=mask,policy_mask=mask,action_gaps=())
    return g.public

def settle(e,g,chosen):
    ids=e._source._backend.CARD_IDS;env=e._source._env
    source=[ids[g.deck[p][0]-1] for p in chosen];fresh,end_rng=expected(source,g.rng)
    def dispatch(t,commit=False):
        raw=g.raw
        for j,pos in enumerate(chosen):
            facts=old.witness().describe(t)
            old.require(facts['active'] and (facts['steps'],facts['task'],facts['selected'],facts['required'])==(g.raw.engine_steps+j,2,j,3),'Stale Astrolabe physical grid')
            cand=[k for k,(cid,up,index) in enumerate(facts['rows']) if index==pos and (cid+1,int(up))==g.deck[pos][:2]]
            old.require(len(cand)==1 and t.is_valid(81+cand[0]) and t.step(81+cand[0]),'Astrolabe occurrence unavailable')
            if commit:raw,frame=e._refresh(raw,81+cand[0])
        if commit:return frame
    clone=env.clone();dispatch(clone)
    result=tuple(tuple(c) for c in cards.observer().deck(clone));vv=g.frame.state.vector;w=tuple(clone.observe())
    wanted=tuple(c for i,c in enumerate(g.deck) if i not in chosen)+tuple((ids.index(key)+1,up,0,False) for key,up in fresh)
    new_max=max(1,vv[1]-3*source.count('Parasite'))
    old.require(result==wanted and (min(vv[0],new_max),new_max,*vv[2:6])==w[:6] and w[6:10]==(3,0,8,0)
                and vv[12:26]==w[12:26] and vv[32:322]==w[32:322] and cards.effects.reader().streams(clone)[1]==end_rng,'Different Astrolabe RNG, physical card or chest result')
    original_state=w
    frame=dispatch(env,True)
    old.require(tuple(env.observe())==original_state and cards.current_deck(e)==wanted and cards.effects.reader().streams(env)[1]==end_rng and frame.supported_actions[171],'Live Astrolabe departed from paired preview')
    return frame

def install(e):
    if getattr(e,'_ordered_permanent_astro',False):return e
    previous=e.step;active=None
    def advance(a,*,frame_id,action_version):
        nonlocal active
        with e._lock:
            f=e._current;env=e._source._env
            if active is not None and f is active.public:
                g=active
                if f.frame_id!=frame_id or e._raw is not g.raw or e._source._current is not g.raw or env.steps!=g.raw.engine_steps:raise old.StaleFrameError('Expired Astrolabe')
                if action_version!=f.action_version:raise old.InterfaceMismatch('Different Astrolabe action version')
                if not isinstance(a,Integral) or isinstance(a,bool) or not 0<=a<len(f.supported_actions) or not f.supported_actions[a]:raise old.UnverifiedSemanticsError('Unsupported Astrolabe selection')
                old.require(cards.current_deck(e)==g.deck and cards.effects.reader().streams(env)[1]==g.rng,'Physical deck or RNG moved')
                if 105<=a<110:
                    slot=a-105;eid=75+slot;v=g.raw.raw_base
                    old.require(env.is_valid(eid) and env.step(eid),'Unavailable Astrolabe potion discard')
                    raw,new=e._refresh(g.raw,eid);w=raw.raw_base
                    old.require(w[:17]==v[:17] and w[17:22]==v[17:17+slot]+(0,)+v[18+slot:22] and w[22:]==v[22:] and cards.current_deck(e)==g.deck and cards.effects.reader().streams(env)[1]==g.rng,'Discard altered the Astrolabe')
                    g.raw,g.frame=raw,new;return show(e,g)
                pos=g.positions[a-110];seq=tuple(x for x in g.selected if x!=pos) if pos in g.selected else (*g.selected,pos)
                if len(seq)<3:g.selected=seq;return show(e,g)
                out=settle(e,g,seq);active=None;return out
            active=None;out=previous(a,frame_id=frame_id,action_version=action_version)
            g=opened(e,f,out,a) if isinstance(a,Integral) and not isinstance(a,bool) else None
            if g is None:return out
            active=g;return show(e,g)
    e.step=advance;e._ordered_permanent_astro=True;return e
def project(f,e):return f
