"""Expose each verified physical card in three retail events, including inventory and preview controls."""
from dataclasses import replace
from pathlib import Path
from numbers import Integral
import json

from experiments.wing_removal_640.session import BOTTLES,NEVER_REMOVE,current_deck,observer
from experiments.common_relic193.rules import relic_id
from silent_env.action193 import choice_action,choice_slot
from silent_env.interface import InterfaceMismatch
from silent_env.runtime import StaleFrameError,UnverifiedSemanticsError
from ...grids import session as grid
from ...event_results.session import relics
from ...shop_extra.session import CARD_TYPES
from ...relic_switches import session as switches
from ...shop_range import session as pot
from ...shop_range.followup import effects
from ...reward_family.ordinary_belt import OrdinaryBelt,unchanged_rewards
from ..discovery_boundaries.smith import references

EVENTS={(grid.EVENT[k],slot):(k,task) for k,slot,task in
        (('LIVING_WALL',0,4),('LIVING_WALL',1,1),('LIVING_WALL',2,3),('PURIFIER',0,4),('WING_STATUE',0,4))}
POOLS=json.loads((Path(__file__).resolve().parents[2]/'deep_events/augmenter/POOLS.json').read_bytes())
EGGS={typ:relic_id(name) for typ,name in [('ATTACK','MOLTEN_EGG'),('SKILL','TOXIC_EGG'),('POWER','FROZEN_EGG')]}
DOLL,CHARM,STONE,FISH,ECTO,BLOODY,FLOWER,BLOOM,ROD,TAIL=map(relic_id,('DU_VU_DOLL','OMAMORI','DARKSTONE_PERIAPT','CERAMIC_FISH','ECTOPLASM','BLOODY_IDOL','MAGIC_FLOWER','MARK_OF_THE_BLOOM','TUNGSTEN_ROD','LIZARD_TAIL'))

def origin(e,f,a):
    raw=e._raw
    if not (f and f.page=='DELEGATED' and not f.done and isinstance(a,Integral) and not isinstance(a,bool)
            and 110<=a<=112 and f.supported_actions[a] and raw is e._source._current and grid.bound(raw)
            and raw.engine_steps==f.engine_steps):return None
    v=f.state.vector
    if v[4] not in (1,2,3) or v[5:9]!=(20,1,0,3) or raw.raw_base[6:10]!=v[6:10]:return None
    matched=[b for b in raw.bindings if b.policy_id==a and b.operation=='choose_event_option']
    if len(matched)!=1:return None
    b=matched[0];j=b.choice_row
    if j is None or b.simulator_id!=81+j or not raw.backend_mask[b.simulator_id] or v[322+6*j:328+6*j]!=(8,j,0,0,0,1):return None
    return EVENTS.get((v[9],j))

def positions(e,raw,cards,task):
    v=raw.raw_base
    if raw is not e._source._current or not grid.bound(raw) or v[6:9]!=(4,0,3) or v[26:29]!=(task,1,0) or len(cards)!=v[22] or grid.deck(v)!=tuple(c[:2] for c in cards):return ()
    names=e._source._backend.CARD_IDS
    if task==3:
        if any(names[c[0]-1] not in grid.KNOWN_CARDS or c[1] not in (0,1) for c in cards):return ()
        slots=tuple(i for i,c in enumerate(cards) if names[c[0]-1] in grid.UPGRADE and not c[1])
    else:
        slots=tuple(i for i,c in enumerate(cards) if not c[3] and names[c[0]-1] not in NEVER_REMOVE)
    refs=references(e._current,e).state.vector[3115:3118]
    if {i for i,c in enumerate(cards) if c[3]}!={int(x)-1 for x in refs if x} or any((rid in v[32:112:2])!=bool(x) for rid,x in zip(BOTTLES,refs)):return ()
    rows=grid.witness().describe(e._source._env);wire=raw.choice_metadata['choices']
    if (not rows['active'] or (rows['task'],rows['required'],rows['selected'],rows['steps'])!=(task,1,0,raw.engine_steps)
            or not 0<len(slots)<=60 or len(slots)!=rows['count'] or len(slots)!=len(wire) or len(slots)!=len(rows['rows'])
            or {j for j,ok in enumerate(raw.backend_mask) if ok and 81<=j<=144}!=set(range(81,81+len(slots)))):return ()
    for j,(i,live,c) in enumerate(zip(slots,rows['rows'],wire)):
        cid,up=cards[i][:2]
        if (tuple(live)!=(cid-1,bool(up),i) or not c['described'] or not c['legal'] or c['kind_name']!='CARD'
                or (c['slot'],c['sim_action'])!=(j,81+j) or c['parameters'][:2]!=(cid,up)
                or c['card_identity']['native_id']!=names[cid-1] or (c['source_ref']['container'],c['source_ref']['public_slot'])!=('gc.info.toSelectCards.public_grid',j)
                or v[322+6*j:328+6*j]!=(1,cid,up,0,0,1)):return ()
    return slots

def payment(e,offer,base,label,old_flags):
    v,w=offer.state.vector,base.state.vector
    if w[3:6]!=v[3:6] or w[16:26]!=v[16:26] or w[706:898]!=v[706:898] or w[2]!=v[2]:return False
    if label!='WING_STATUE':return v[:2]==w[:2] and relics(v)==relics(w)
    cost=7-int(ROD in v[32:112:2]);before=dict(relics(v))
    if v[0]>cost:return w[:2]==(v[0]-cost,v[1]) and relics(v)==relics(w)
    if TAIL not in before or before[TAIL]!=0 or BLOOM in before:return False
    flags=switches.reader().read(e._source._env,base.engine_steps)
    return (old_flags and old_flags[0] and not old_flags[4] and flags[0] and flags[4] and
            w[:2]==(max(1,int(v[1])//2),v[1]) and dict(relics(w))==before)

def receipt(e,p,j):
    v=p.raw.raw_base;hp,mx,gold=map(int,v[:3]);held=dict(relics(v))
    i=p.positions[j];card=p.cards[i];names=e._source._backend.CARD_IDS
    source=names[card[0]-1];cards=list(p.cards)
    initial=effects.reader().streams(e._source._env)[1];stream=effects.Sequence(initial)
    if p.task==3:cards[i]=(card[0],card[1]+1,card[2],card[3])
    else:
        del cards[i]
        if source=='Parasite':mx=max(1,mx-3);hp=min(hp,mx)
        curse=source in POOLS['curse']
        if curse and DOLL in held:held[DOLL]-=1
        if p.task==1:
            source_pool=next((pool for pool in POOLS.values() if source in pool),None)
            if source_pool is None:
                if source not in ('Strike_G','Defend_G','Neutralize','Survivor'):return None
                source_pool=POOLS['green']
            allowed=[name for name in source_pool if name!=source]
            face=allowed[stream.integer(len(allowed))]
            if curse and held.get(CHARM,0)>1:held[CHARM]-=1
            else:
                if curse and DOLL in held:held[DOLL]+=1
                if curse and STONE in held:
                    mx+=6
                    if BLOOM not in held:hp=min(mx,hp+6)
                if FISH in held and ECTO not in held:
                    gold+=9
                    if BLOODY in held and BLOOM not in held:hp=min(mx,hp+(8 if FLOWER in held else 5))
                cid=names.index(face)
                typ=CARD_TYPES.get(str(cid))
                cards.append((cid+1,int(EGGS.get(typ) in held),0,False))
    return tuple(cards),(hp,mx,gold),tuple(held.items()),stream.state()

def settles(env,receipt):
    if receipt is None:return False
    cards,stats,held,rng=receipt;v=tuple(env.observe())
    return (v[6]==5 and v[:3]==stats and tuple(tuple(c) for c in observer().deck(env))==cards and
            relics(v)==held and effects.reader().streams(env)[1]==rng)

def available(e,p):
    out=[]
    for j in range(len(p.positions)):
        t=e._source._env.clone()
        if t.is_valid(81+j) and t.step(81+j) and settles(t,receipt(e,p,j)):out.append(j)
    return tuple(out)

def page(e,p,phase):
    base=p.mapped or p.base;raw=p.final_raw or p.raw
    v=list(base.state.vector if phase in ('GRID','PREVIEW') else p.offer.state.vector)
    physical=raw.raw_base;v[:3]=physical[:3];v[16:26]=physical[16:26];v[32:112]=physical[32:112]
    v[706:898]=base.state.vector[706:898];v[2586:2683]=base.state.vector[2586:2683]
    v[3114:3118]=references(base,e).state.vector[3114:3118];v[9]=grid.EVENT[p.label]
    v[2770:2775]=switches.project(base,e).state.vector[2770:2775]
    if phase in ('GRID','PREVIEW'):
        n=len(p.positions)
        v[2683:2748]=[2,*[203+i for i in p.positions],*([0]*(64-n))]
        v[28]=int(phase=='PREVIEW');v[1769]=0 if phase=='PREVIEW' else n
        for j in range(n):v[325+6*j]=int(p.selected==j);v[327+6*j]=int(phase=='GRID')
        rights={choice_action(j) for j in p.selectable} if phase=='GRID' else {172,173}
        expected={choice_action(j) for j in range(n)} if phase=='GRID' else {172,173}
    else:
        v[26:29]=[0,0,0];v[322:706]=[8,0,0,0,0,1]+[0]*378;v[1769]=1;v[1763]=physical[22]
        v[2683:2748]=[2]+[0]*64;v[2968:3114]=[2,1 if phase=='PRAYER' or p.label!='WING_STATUE' else 2]+[0]*144
        rights={110};expected={110}
    drinks={};pairs={(b.policy_id,b.simulator_id) for b in raw.bindings if b.operation=='fixed'}
    for j,item in enumerate(physical[17:17+int(physical[16])]):
        if not item:continue
        expected.add(105+j)
        if (105+j,75+j) in pairs and raw.backend_mask[75+j]:rights.add(105+j)
        if item not in pot.OUTSIDE:continue
        a,eid=70+j,50+5*j;expected.add(a)
        if (a,eid) not in pairs or not raw.backend_mask[eid]:continue
        t=e._source._env.clone()
        rng=effects.reader().streams(t)[0] if item==effects.BREW else None
        if t.is_valid(eid) and t.step(eid) and unchanged_rewards(physical,t.observe(),j) and OrdinaryBelt._drink(physical,t.observe(),j,rng,t):
            rights.add(a);drinks[a]=eid
    p.phase,p.drinks=phase,drinks
    label='WING_PRAYER_CONTINUE' if phase=='PRAYER' else ('WING_REMOVE_' if p.label=='WING_STATUE' else grid.PREFIX)+phase
    bits=tuple(a in rights for a in range(len(base.supported_actions)))
    e._current=replace(base,page=label,frame_id=str(grid.uuid4()),state=replace(base.state,vector=tuple(v)),supported_actions=bits,policy_mask=bits if rights==expected else None,action_gaps=() if rights==expected else ('event_deck_choice_or_inventory_unverified',))
    return e._current

def install(e):
    previous=e.step;active=None
    def advance(a,*,frame_id,action_version):
        nonlocal active
        with e._lock:
            f=e._current
            if active is not None and f is active.public:
                p=active;raw=p.final_raw or p.raw;env=e._source._env
                if f.frame_id!=frame_id or raw is not e._raw or raw is not e._source._current or raw.engine_steps!=env.steps:raise StaleFrameError('Event inventory or physical card selection expired')
                if f.action_version!=action_version:raise InterfaceMismatch('Different event action version')
                if isinstance(a,bool) or not isinstance(a,Integral) or not 0<=a<len(f.supported_actions) or not f.supported_actions[a]:raise UnverifiedSemanticsError('Unavailable physical event input')
                if a in p.drinks or 105<=a<110:
                    eid=p.drinks.get(a,75+a-105)
                    old=raw.raw_base;slot=a-(70 if a in p.drinks else 105)
                    rng=effects.reader().streams(env)[0] if old[17+slot]==effects.BREW else None
                    grid.require(env.is_valid(eid) and env.step(eid) and env.steps==raw.engine_steps+1,'Unexpected potion input')
                    now,base=e._refresh(raw,eid);w=now.raw_base
                    if a in p.drinks: grid.require(unchanged_rewards(old,w,slot) and OrdinaryBelt._drink(old,w,slot,rng,env),'Unbound potion effect')
                    else: grid.require(w[:17]==old[:17] and w[17:22]==old[17:17+slot]+(0,)+old[18+slot:22] and w[22:322]==old[22:322],'Unbound potion discard')
                    if p.mapped:p.final_raw,p.mapped=now,base
                    else:
                        p.base,p.raw=base,now
                        grid.require(positions(e,now,p.cards,p.task)==p.positions,'Inventory altered the grid')
                        p.selectable=available(e,p)
                    p.public=page(e,p,p.phase);return p.public
                if p.phase=='LEAVE':
                    active=None;e._current=p.mapped;return e._current
                if p.phase=='PRAYER':
                    p.public=page(e,p,'GRID');return p.public
                grid.require(current_deck(e)==p.cards and positions(e,raw,p.cards,p.task)==p.positions,'Physical source moved')
                if p.phase=='GRID':
                    p.selected=choice_slot(a);p.public=page(e,p,'PREVIEW');return p.public
                if a==173:
                    p.selected=None;p.public=page(e,p,'GRID');return p.public
                check=receipt(e,p,p.selected);eid=81+p.selected
                grid.require(env.is_valid(eid) and env.step(eid) and env.steps==raw.engine_steps+1 and settles(env,check),'Different physical event result')
                p.final_raw,p.mapped=e._refresh(raw,eid)
                grid.require(p.mapped.page=='DELEGATED' and p.mapped.state.vector[6]==5,'Unexpected post-event screen')
                p.public=page(e,p,'LEAVE');return p.public
            active=None
            found=origin(e,f,a)
            cards=current_deck(e) if found else ()
            old_flags=switches.reader().read(e._source._env,f.engine_steps) if found and found[0]=='WING_STATUE' and TAIL in f.state.vector[32:112:2] else None
            result=previous(a,frame_id=frame_id,action_version=action_version)
            if not found or not result.action_gaps:return result
            label,task=found;base=result
            if result.page==grid.PREFIX+'GRID' and e._r7_picker:base=e._r7_picker.base
            if base.page!='GRID_UNVERIFIED' or current_deck(e)!=cards or not payment(e,f,base,label,old_flags):return result
            slots=positions(e,e._raw,cards,task)
            if not slots:return result
            p=grid.Picker(task,label,f,base,e._raw,cards,slots,())
            p.selectable=available(e,p)
            if not p.selectable:return result
            active=p;e._r7_picker=None
            p.public=page(e,p,'PRAYER' if label=='WING_STATUE' else 'GRID')
            return p.public
    e.step=advance
    return e
