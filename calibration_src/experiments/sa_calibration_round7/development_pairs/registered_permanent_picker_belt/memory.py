"""Expose the observed belts on stable single-card discard grids and retain the identity chosen before settlement."""
from dataclasses import replace
from functools import lru_cache
from numbers import Integral
from pathlib import Path
from tempfile import TemporaryDirectory
from silent_env.interface import InterfaceMismatch
from silent_env.runtime import StaleFrameError,UnverifiedSemanticsError
from ...liquid_memories.single import session as single
from ...selection_inventory import belt
from ...shop_range.audit import POT,REL
from ..registered_selection_controls.session import START
from ..registered_hand_bottle_rules.bark import souls
from . import smith
HERE=Path(__file__).resolve().parent
GAP='remaining_grid_inventory_actions_unverified'
NAMES={'STRENGTH_POTION','COLORLESS_POTION','GHOST_IN_A_JAR','FAIRY_POTION','GAMBLERS_BREW','BLESSING_OF_THE_FORGE','LIQUID_BRONZE','CUNNING_POTION','DUPLICATION_POTION','EXPLOSIVE_POTION','FLEX_POTION'}
TRACED_DISCARDS={'Strike_G','Slice','Defend_G'}
RELICS={'CERAMIC_FISH','DARKSTONE_PERIAPT','FUSION_HAMMER','GOLDEN_IDOL','HORN_CLEAT','NEOWS_LAMENT','PHILOSOPHERS_STONE','RING_OF_THE_SNAKE','WARPED_TONGS','WRIST_BLADE'}
@lru_cache
def reader():
    with TemporaryDirectory() as d:return belt.build(d,HERE/'queued.cpp','_r7_full_liquid_grid')
def context(e,f):
    if not getattr(e,'_memory_belt_origin_checked',False) or f is None or f.done or f.page!=single.PAGE or f.action_gaps!=(GAP,) or f.state.vector[5:8]!=(20,9,1):return None
    mem=getattr(e,'_single_memory',None)
    if not mem:return None
    raw,hand,pile=mem;v=f.state.vector;en=e._source._env;images=raw.choice_metadata['choices'];slots=[j for j,z in enumerate(v[17:19]) if z]
    if (raw is not e._raw or raw is not e._source._current or raw.engine_steps!=f.engine_steps or raw.packet_sha256!=raw.choice_metadata['packet_sha256'] or
        v[16:22]!=raw.raw_base[16:22] or v[16]!=2 or len(slots)!=1 or not reader().empty(en,raw.engine_steps) or single.objects(en)!=(hand,pile) or
        len(images)!=len(pile) or not 2<=len(pile)<=60 or len(hand)>=10 or {REL.get(w) for w in v[32:112:2] if w}-RELICS):return None
    for i,(card,item) in enumerate(zip(pile,images)):
        if (item['kind_name']!='CARD' or not item['legal'] or item['slot']!=i or item['sim_action']!=81+i or item['source_ref']['container']!='bc.cards.discardPile'
                or item['source_ref']['public_slot']!=i or item['card_identity']['observation_id']!=card[0] or not en.is_valid(81+i)):return None
    slot=slots[0];wire=int(v[17+slot]);name=POT.get(wire)
    if name not in NAMES or (name=='GAMBLERS_BREW' and not hand) or (name=='CUNNING_POTION' and len(hand)>6):return None
    keys={105+slot:(slot,wire,False,-1)}
    if name!='FAIRY_POTION':keys[70+slot]=(slot,wire,True,-1)
    if name=='EXPLOSIVE_POTION':
        alive=[j for j in range(5) if v[999+52*j]]
        if len(alive)!=1:return None
        t=alive[0];keys[75+5*t+slot]=(slot,wire,True,t)
    return keys

def watch_input(e,f,a):
    if f is None or f.done or not f.state.vector[7] or not isinstance(a,Integral) or isinstance(a,bool):return None
    v=f.state.vector
    if f.page=='DELEGATED' and v[905]==1:
        if 0<=a<60:
            hand,pile=single.objects(e._source._env);slot=a%10
            if slot<len(hand):return ('play',hand[slot],pile)
        if 70<=a<75 and POT.get(v[17+a-70])=='ENTROPIC_BREW':return ('brew',None,None)
        if a==170:return ('turn',None,None)
    if f.page=='DELEGATED' and v[905]==2 and a==172 and e._memory_discard_cast is not None:
        order=e._raw.hand_order
        if order.active and len(order.selected)==1 and e._raw.choice_metadata['selection']['task_name']=='DISCARD':
            hand,pile=single.objects(e._source._env);return ('confirm',hand[order.selected[0]],pile)
    return None

def record_origin(e,b,a,f,watch):
    v=f.state.vector
    if f.done or not v[7]:e._memory_discard_cast=None;e._memory_belt_origin_checked=True;return
    if b is None or not b.state.vector[7]:e._memory_discard_cast=None;e._memory_belt_origin_checked=True;return
    if watch:
        op,card,pile=watch
        if op in ('brew','turn'):
            e._memory_belt_origin_checked=f.page=='DELEGATED' and v[905]==1;e._memory_discard_cast=None;return
        _,now=single.objects(e._source._env);name=e._source._backend.CARD_IDS[card[0]-1]
        if op=='confirm':
            e._memory_belt_origin_checked=(f.page==single.PAGE and len(now)==len(pile)+2 and now[:-2]==pile and
                (now[-2][1],now[-1][1])==(card[1],e._memory_discard_cast));e._memory_discard_cast=None;return
        e._memory_discard_cast=card[1] if name=='Acrobatics' and f.page=='DELEGATED' and v[905]==2 and e._raw.choice_metadata['selection']['task_name']=='DISCARD' else None
        e._memory_belt_origin_checked=(f.page=='DELEGATED' and v[905]==1 and ((name in TRACED_DISCARDS and now==pile+(card,)) or (name=='Shiv' and now==pile)))
        return
    if f.page==single.PAGE and b.page!='DELEGATED':e._memory_belt_origin_checked=False
    elif f.page=='DELEGATED' and v[905]==1 and b.page!=single.PAGE:e._memory_belt_origin_checked=False

def install(e):
    if getattr(e,'_full_liquid_belt_installed',False):return e
    e._full_liquid_belt_installed=True
    smith.install(e);e._memory_belt_origin_checked=True;e._memory_discard_cast=None;old=e.step;e._memory_bottle_seen=False;e._memory_bottle_pending=None
    def show(f):
        extra=context(e,f)
        if extra:
            bits=tuple(on or i in extra for i,on in enumerate(f.supported_actions));e._current=replace(f,supported_actions=bits,policy_mask=bits,action_gaps=());e._memory_bottle_controls=(f,extra);return e._current
        e._memory_bottle_controls=None;return f
    def step(a,*,frame_id,action_version):
        with e._lock:
            f=e._current;entry=getattr(e,'_memory_bottle_controls',None);pending=e._memory_bottle_pending;env=e._source._env
            is_input=isinstance(a,Integral) and not isinstance(a,bool)
            if entry and f and f.page==single.PAGE and is_input and a in entry[1]:
                orig,keys=entry
                if f.frame_id!=frame_id or f.action_version!=action_version or context(e,orig)!=keys:raise StaleFrameError('Changed original memory or potion')
                raw,hand,pile=e._single_memory;slot,wire,drink,target=keys[a];reader().take(env,raw.engine_steps,slot,wire,drink,target)
                new,post=e._refresh(raw,50+slot*5+max(0,target) if drink else 75+slot);want=list(raw.raw_base);want[17+slot]=0
                if new.raw_base!=tuple(want) or single.objects(env)!=(hand,pile):raise InterfaceMismatch('Potion changed the open discard grid')
                e._single_memory=(new,hand,pile);bits=tuple(110<=j<110+len(pile) for j in range(len(f.supported_actions)))
                e._memory_bottle_pending=new if drink else None;e._memory_bottle_seen|=drink;e._memory_bottle_controls=None
                e._current=replace(post,page=single.PAGE,supported_actions=bits,policy_mask=bits,action_gaps=());return show(e._current)
            flights=getattr(e,'_memory_live_flights',())
            if (pending or flights) and f and f.page==single.PAGE and is_input and 110<=a<170:
                raw,hand,pile=e._single_memory;idx=a-110
                if (pending and raw is not pending) or raw is not e._raw or raw is not e._source._current or f.frame_id!=frame_id or action_version!=f.action_version or single.objects(env)!=(hand,pile):raise StaleFrameError('Changed memory selection after potion')
                if not idx<len(pile) or not f.supported_actions[a]:raise UnverifiedSemanticsError('Unknown discard occurrence')
                chosen=pile[idx];h,d=reader().choose(env,raw.engine_steps,idx,chosen[1],bool(pending));expected=(*chosen[:4],min(0,chosen[4]),*chosen[5:])
                if tuple(map(tuple,h))!=hand+(expected,) or tuple(map(tuple,d))!=pile[:idx]+pile[idx+1:]:raise InterfaceMismatch('Memory returned the wrong card before bottle settlement')
                if chosen[1] in flights:
                    received=[r for r in single.objects(env)[0] if r[1]==chosen[1]]
                    if len(received)!=1 or souls.restore_returned(env,env.steps,flights,received)!=(chosen[1],):raise InterfaceMismatch('Original card landing reset an unexpected occurrence')
                e._current=e._single_memory=e._memory_bottle_pending=None
                return show(e._refresh(raw,81+idx)[1])
            observed=watch_input(e,f,a);result=old(a,frame_id=frame_id,action_version=action_version)
            record_origin(e,f,a,result,observed);return show(result)
    e.step=step;return e

def project(f,e):return f

def project_queue(f,e):
    if not getattr(e,'_memory_bottle_seen',False) or f.done or not f.state.vector[7]:return f
    effects=reader().shown(e._source._env)
    if not any(effects):return f
    v=list(f.state.vector)
    for i,w in enumerate(effects,START):
        if w:
            if v[i] not in (0,w):raise InterfaceMismatch('Overlapping memory potion effects')
            v[i]=w
    return replace(f,state=replace(f.state,vector=tuple(v)))
