"""Bottle permissions and deferred effects on the physical single-card Liquid Memories grid."""
from dataclasses import replace
from functools import lru_cache
from numbers import Integral
from pathlib import Path
from tempfile import TemporaryDirectory

from silent_env.interface import InterfaceMismatch
from silent_env.runtime import StaleFrameError
from ...liquid_memories.single import session as single
from ...selection_inventory import belt
from ...shop_range.audit import POT,REL

GAP='remaining_grid_inventory_actions_unverified'
KINDS={'EXPLOSIVE_POTION','GAMBLERS_BREW','FAIRY_POTION'}
RELICS={'RING_OF_THE_SNAKE','NEOWS_LAMENT'}

@lru_cache
def kernel():
    with TemporaryDirectory() as tmp:return belt.build(tmp,Path(__file__).with_name('effects.cpp'),'_r7_liquid_belt')

def controls(engine,frame):
    if frame is None or frame.done or frame.page!=single.PAGE:return None
    witness=getattr(engine,'_single_memory',None)
    if witness is None:return None
    raw,hand,pile=witness
    env=engine._source._env
    values=frame.state.vector
    if (raw is not engine._raw or raw is not engine._source._current or
            not frame.engine_steps==env.steps==raw.engine_steps or values[16:22]!=raw.raw_base[16:22] or
            raw.packet_sha256!=raw.choice_metadata['packet_sha256'] or
            raw.choice_metadata['selection']['task_name']!='LIQUID_MEMORIES_POTION' or
            single.objects(env)!=(hand,pile)):
        return None
    present={i:POT.get(w) for i,w in enumerate(values[17:17+int(values[16])]) if w}
    if len(present)!=1 or any(REL.get(w) not in RELICS for w in values[32:112:2] if w):return None
    slot,name=next(iter(present.items()))
    if (name not in KINDS or name=='GAMBLERS_BREW' and not hand
            or any(kernel().pending_counts(env,raw.engine_steps))):return None
    return {105+slot} | ({70+slot} if name!='FAIRY_POTION' else set())

def project(frame,engine):
    if not getattr(engine,'_liquid_belt_used',False) or frame.done or not frame.state.vector[7]:return frame
    pending=kernel().queue(engine._source._env)
    if not any(pending):return frame
    v=list(frame.state.vector)
    if len(v)<3223:raise InterfaceMismatch('Missing signed action queue')
    for i,code in enumerate(pending,3173):
        if code:
            if v[i]:raise InterfaceMismatch('Two pending effects occupy one queue entry')
            v[i]=code
    return replace(frame,state=replace(frame.state,vector=tuple(v)))

def install(engine):
    if engine._current is not None or getattr(engine,'_liquid_belt_installed',False):raise InterfaceMismatch('Install once before reset')
    engine._liquid_belt_installed=True
    prior=engine.step
    def show(f):
        keys=controls(engine,f)
        if keys is None:return f
        mask=tuple(b or i in keys for i,b in enumerate(f.supported_actions))
        gaps=tuple(g for g in f.action_gaps if g!=GAP)
        engine._current=replace(f,supported_actions=mask,policy_mask=None if gaps else mask,action_gaps=gaps)
        return engine._current
    def advance(action,*,frame_id,action_version):
        with engine._lock:
            f=engine._current
            deferred=f is not None and f.page==single.PAGE and getattr(engine,'_liquid_belt_selection',None) is engine._raw
            extra=controls(engine,f)
            number=isinstance(action,Integral) and not isinstance(action,bool)
            is_item=number and extra and action in extra
            is_pick=number and deferred and 110<=action<110+len(engine._single_memory[2])
            if not (is_item or is_pick):return show(prior(action,frame_id=frame_id,action_version=action_version))
            if frame_id!=f.frame_id:raise StaleFrameError('Expired Liquid Memories belt frame')
            if f.action_version!=action_version or not f.supported_actions[action]:raise InterfaceMismatch('Unbound memory action')
            raw,hand,pile=engine._single_memory
            env=engine._source._env
            if raw is not engine._raw or env.steps!=raw.engine_steps or single.objects(env)!=(hand,pile):raise StaleFrameError('Memory targets changed')
            if is_pick:
                slot=action-110
                eid=81+slot
                if not env.is_valid(eid) or not env.step(eid):raise InterfaceMismatch('Discard target did not execute')
                post_hand,rest=kernel().settled_piles(env,raw.engine_steps)
                target=pile[slot];received=(*target[:4],min(target[4],0),*target[5:])
                if tuple(map(tuple,post_hand))!=hand+(received,) or tuple(map(tuple,rest))!=pile[:slot]+pile[slot+1:]:
                    raise InterfaceMismatch('Deferred effect lost the chosen card or reordered the discard')
                engine._single_memory=engine._liquid_belt_selection=None
                return engine._refresh(raw,eid)[1]
            drink=action<105
            slot=action-(70 if drink else 105)
            wire=int(raw.raw_base[17+slot])
            if drink:
                kernel().drink(env,raw.engine_steps,slot,wire)
                engine._liquid_belt_used=True
            else:belt.kernel().apply(env,raw.engine_steps,int(raw.raw_base[26]),slot,wire,False)
            new,after=engine._refresh(raw,50+5*slot if drink else 75+slot)
            wanted=list(raw.raw_base);wanted[17+slot]=0
            if new.raw_base!=tuple(wanted) or single.objects(env)!=(hand,pile):
                raise InterfaceMismatch('Potion disturbed the open Liquid Memories grid')
            engine._single_memory=(new,hand,pile)
            engine._liquid_belt_selection=new if drink else None
            mask=tuple(110<=i<110+len(pile) for i in range(len(after.supported_actions)))
            engine._current=replace(after,page=single.PAGE,supported_actions=mask,policy_mask=mask,action_gaps=())
            return engine._current
    engine.step=advance
    return engine
