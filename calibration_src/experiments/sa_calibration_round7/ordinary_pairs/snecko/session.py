"""Allow real potion consumption without confirming an open hand selection; publish both physical waiting actions."""
from dataclasses import replace
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory
from ...selection_inventory import belt
from ...shop_range.audit import POT,REL
from ...ordinary_pairs.brew.session import Session as ParentSession
from silent_env.runtime import StaleFrameError,UnverifiedSemanticsError
from silent_env.interface import InterfaceMismatch
from numbers import Integral
HERE=Path(__file__).resolve().parent
WIRE=next(i for i,n in POT.items() if n=='SNECKO_OIL')
TOY=next(i for i,n in REL.items() if n=='TOY_ORNITHOPTER')
BARK=next(i for i,n in REL.items() if n=='SACRED_BARK')
START=3173
DRAW,COST,DOUBLE=(6*WIRE+i for i in range(3))
@lru_cache
def observer():
    with TemporaryDirectory() as tmp:return belt.build(tmp,HERE/'oil.cpp','_r7_snecko_costs')
def install(e):
    if getattr(e,'_oil_installed',False):return e
    prior=e.step
    def advance(a,*,frame_id,action_version):
        with e._lock:
            f=e._current;raw=e._raw;env=e._source._env
            if (f is None or isinstance(a,bool) or not isinstance(a,Integral) or not 70<=a<75 or f.done or f.page!='DELEGATED'
                or f.frame_id!=frame_id or action_version!=f.action_version or not f.supported_actions[a] or not f.state.vector[7]
                or f.state.vector[17+a-70]!=WIRE or raw is not e._source._current or f.engine_steps!=raw.engine_steps
                or raw.choice_metadata['selection']['input_state']!=1):
                return prior(a,frame_id=frame_id,action_version=action_version)
            kernel=observer();kernel.arm(env,f.engine_steps,a-70)
            try:return prior(a,frame_id=frame_id,action_version=action_version)
            finally:kernel.disarm(env)
    e.step=advance;e._oil_installed=True;return e

class Session(ParentSession):
    def project(self,f):
        self.original=f;self.slots=set();v=f.state.vector;e=self.engine;env=e._source._env;raw=e._raw
        if self.used and not f.done and v[7]:
            values=list(v)
            for i,code in enumerate(observer().queue(env)):
                if code:
                    if values[START+i] or code not in (DRAW,COST,DOUBLE):raise InterfaceMismatch('Overlapping queued potion effect')
                    values[START+i]=code
            f=replace(f,state=replace(f.state,vector=tuple(values)))
        if (not f.done and f.page in ('DELEGATED','SETUP_HAND') and v[5:8]==(20,9,1) and WIRE in v[17:22]
                and TOY not in v[32:112:2] and raw is e._source._current and f.engine_steps==raw.engine_steps
                and raw.choice_metadata['selection']['combat_select_active'] and belt.GAP in f.action_gaps and observer().capacity(env)):
            for j,wire in enumerate(v[17:17+int(v[16])]):
                if wire==WIRE and f.supported_actions[105+j] and not f.supported_actions[70+j]:self.slots.add(j)
        if self.slots:
            mask=tuple(on or i-70 in self.slots for i,on in enumerate(f.supported_actions))
            complete=all(not item or j in self.slots or (f.supported_actions[105+j] and (f.supported_actions[70+j] or POT.get(item)=='FAIRY_POTION')) for j,item in enumerate(v[17:22]))
            gaps=tuple(g for g in f.action_gaps if not (complete and g==belt.GAP))
            f=replace(f,supported_actions=mask,policy_mask=None if gaps else mask,action_gaps=gaps)
        self.public=f;return f
    def step(self,a,*,frame_id,action_version,**kwargs):
        with self.lock:
            f=self.public
            if not f or f.frame_id!=frame_id:raise StaleFrameError('Expired hand potion frame')
            if f.action_version!=action_version:raise InterfaceMismatch('Snecko Oil interface changed')
            if not isinstance(a,Integral) or isinstance(a,bool) or not 0<=a<len(f.supported_actions) or not f.supported_actions[a]:
                raise UnverifiedSemanticsError('Unavailable potion or hand decision')
            params=dict(frame_id=frame_id,action_version=self.original.action_version,**kwargs)
            if a-70 not in self.slots:
                normal=(70<=a<75 and f.state.vector[7] and f.state.vector[905]==1 and f.state.vector[17+a-70]==WIRE)
                fresh=self.delegate.step(a,**params)
                if normal:self.used=True
                return self.project(fresh)
            env=self.engine._source._env;k=observer();rng=k.rng(env);slot=a-70
            fresh=self.delegate.step(105+slot,**params)
            if fresh.engine_steps!=f.engine_steps+1 or fresh.page!=f.page or fresh.state.vector[17+slot] or k.rng(env)!=rng:
                raise InterfaceMismatch('The original picker changed while freeing the consumed bottle slot')
            k.enqueue(env,fresh.engine_steps,slot);self.used=True
            return self.project(fresh)

def attach(owner,e):
    install(e)
    return Session(owner,e)
