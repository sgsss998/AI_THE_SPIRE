"""Preserve the live hand decision while the original queues one rolled bottle per physical belt slot."""
from dataclasses import replace
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import RLock
from numbers import Integral
from silent_env.interface import InterfaceMismatch
from silent_env.runtime import StaleFrameError, UnverifiedSemanticsError
from ...selection_inventory import belt
from ...shop_range.followup import effects

HERE=Path(__file__).parent
GRANT=512
START=3173
KNOWN_WIRES={p['wire'] for p in effects.POOL if p['id']!='Fruit Juice'}

@lru_cache
def reader():
    with TemporaryDirectory() as temp:
        return belt.build(temp,HERE/'grants.cpp','_r7_delayed_potion_grants')

def forecast(before,capacity):
    stream=effects.Sequence(before)
    bottles=[]
    for _ in range(capacity):
        roll=stream.integer(100)
        tier='COMMON' if roll<65 else 'UNCOMMON' if roll<90 else 'RARE'
        stream.integer(len(effects.POOL))
        while True:
            face=effects.POOL[stream.integer(len(effects.POOL))]
            if face['rarity']==tier and face['id']!='Fruit Juice':
                bottles.append(face['wire'])
                break
    return bottles,stream.state()

class Session:
    def __init__(self,delegate,engine):
        self.delegate=delegate
        self.engine=engine
        self.lock=RLock()
        self.used=False
        self.public=None
    def __getattr__(self,name):
        return getattr(self.delegate,name)
    def project(self,frame):
        self.original=frame
        self.slots=set()
        v=frame.state.vector
        env=self.engine._source._env
        if v[7] and self.used:
            values=list(v)
            for i,wire in enumerate(reader().queue(env)):
                if wire:
                    if wire not in KNOWN_WIRES or values[START+i]:
                        raise InterfaceMismatch('A potion grant overlaps a different pending effect')
                    values[START+i]=GRANT+wire
            frame=replace(frame,state=replace(frame.state,vector=tuple(values)))
        raw=self.engine._raw
        if (not frame.done and frame.page in ('DELEGATED','SETUP_HAND') and v[5:8]==(20,9,1)
                and effects.BREW in v[17:22] and effects.base.TOY not in v[32:112:2]
                and raw is self.engine._source._current and raw.engine_steps==frame.engine_steps
                and raw.choice_metadata['selection']['combat_select_active'] and belt.GAP in frame.action_gaps):
            for slot,wire in enumerate(v[17:22]):
                if wire==effects.BREW and frame.supported_actions[105+slot] and not frame.supported_actions[70+slot]:
                    try: before,rolled,final=reader().plan(env,frame.engine_steps,slot)
                    except ValueError:continue
                    if (list(rolled),tuple(final))!=forecast(before,int(v[16])):
                        raise InterfaceMismatch('Combat potion rarity, selection or random stream disagrees with the original')
                    self.slots.add(slot)
        if self.slots:
            complete=all(not wire or j in self.slots for j,wire in enumerate(v[17:22]))
            rights=tuple(bit or i-70 in self.slots for i,bit in enumerate(frame.supported_actions))
            gaps=tuple(g for g in frame.action_gaps if not (complete and g==belt.GAP))
            frame=replace(frame,supported_actions=rights,policy_mask=None if gaps else rights,action_gaps=gaps)
        self.public=frame
        return frame
    def reset(self,*args,**kwargs):
        with self.lock:
            self.used=False
            return self.project(self.delegate.reset(*args,**kwargs))
    def reset_fixture(self,*args,**kwargs):
        with self.lock:
            self.used=False
            return self.project(self.delegate.reset_fixture(*args,**kwargs))
    def real_action_mask(self,*,frame_id):
        if self.public is None or self.public.frame_id!=frame_id:raise StaleFrameError('Expired hand decision')
        return self.public.policy_mask
    def step(self,action,*,frame_id,action_version,**kwargs):
        with self.lock:
            f=self.public
            if not f or f.frame_id!=frame_id:raise StaleFrameError('Expired hand decision')
            if action_version!=f.action_version:raise InterfaceMismatch('Entropic Brew interface changed')
            if not isinstance(action,Integral) or isinstance(action,bool) or not 0<=action<len(f.supported_actions) or not f.supported_actions[action]:
                raise UnverifiedSemanticsError('Unavailable hand decision')
            args=dict(frame_id=frame_id,action_version=self.original.action_version,**kwargs)
            if action-70 not in self.slots:return self.project(self.delegate.step(action,**args))
            slot=action-70
            env=self.engine._source._env
            initial,wires,final=reader().plan(env,f.engine_steps,slot)
            result=self.delegate.step(105+slot,**args)
            if result.engine_steps!=f.engine_steps+1 or result.page!=f.page or result.state.vector[17+slot]:
                raise InterfaceMismatch('Physical bottle removal failed')
            reader().enqueue(env,result.engine_steps,slot,wires,initial)
            if tuple(reader().stream(env))!=tuple(final):
                raise InterfaceMismatch('Entropic Brew consumed an unexpected random call')
            self.used=True
            return self.project(result)
