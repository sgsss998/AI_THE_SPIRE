"""Hold the real 60 Hz escape timer open for a quick action, or consume it with explicit action 223."""
from dataclasses import replace
from numbers import Integral
from threading import RLock
from silent_env.interface import InterfaceMismatch
from silent_env.runtime import StaleFrameError,UnverifiedSemanticsError
from .. import belt
from ...special_loot.smoke import SMOKE,EmptySmokeLoot
from .kernel import reader

TAG='+hand-escape-clock-v1'
UNBOUND_WAIT='escape_transition_missing_parent_dispatch'
WAIT=223
WIDTH=224
SUFFIX=1
# The retail float timer subtracts float(1/60) until strictly negative.
INITIAL_TICKS=151

class TimedEscape:
    def __init__(self,delegate,engine):
        self.delegate=delegate;self.engine=engine;self.lock=RLock();self.original=None
        self.public=None;self.remaining=0;self.waiting=False;self.did_wait=False
        self._install_wait()
    def __getattr__(self,name):return getattr(self.delegate,name)
    def _install_wait(self):
        e=self.engine;stack=e._inner.delegate;step=e.step;capture=stack._capture
        def render(source):
            f=capture(source)
            if self.waiting and f.page=='REWARD_UNVERIFIED' and stack._reward is None:
                stack._reward=EmptySmokeLoot(stack._provider,stack._delegate)
                return capture(source)
            return f
        def request(action_id,*,frame_id,action_version):
            if not self.waiting:return step(action_id,frame_id=frame_id,action_version=action_version)
            with e._lock:
                if self.did_wait or e._current is None or e._current.frame_id!=frame_id or e._current.action_version!=action_version:
                    raise StaleFrameError('Expired escape transition')
                raw=e._raw;env=e._source._env
                if raw is not e._source._current or raw.engine_steps!=env.steps or not reader().pending(env):
                    raise StaleFrameError('Physical escape source changed')
                reader().elapsed(env,env.steps)
                self.did_wait=True
                e._current=None
                _,out=e._refresh(raw,-1)
                return out
        stack._capture=render;e.step=request

    def _smoke_slots(self,f):
        if (self.remaining or f.done or f.page not in ('DELEGATED','SETUP_HAND') or
            f.state.vector[5:8]!=(20,9,1) or f.state.vector[905]!=2 or SMOKE not in f.state.vector[17:22]):return set()
        e=self.engine
        if e._raw is not e._source._current or not e._raw.choice_metadata['selection']['combat_select_active']:return set()
        slots={j for j,w in enumerate(f.state.vector[17:22]) if w==SMOKE and f.supported_actions[105+j]}
        return {j for j in slots if reader().allowed(e._source._env,f.engine_steps,j)}
    def _project(self,f):
        self.original=f;bits=list(f.supported_actions)
        if len(bits) not in (193,223):raise InterfaceMismatch('Expected the five or seven entity contract')
        bits.extend([False]*(WIDTH-len(bits)));slots=self._smoke_slots(f);gaps=f.action_gaps
        complete=f.policy_mask is not None
        for j in slots:bits[70+j]=True
        if slots and belt.GAP in gaps:
            known=True
            for j,w in enumerate(f.state.vector[17:22]):
                if not w or j in slots or belt.POT.get(int(w))=='FAIRY_POTION':continue
                if not (bits[70+j] or any(bits[75+5*k+j] for k in range(5))):known=False
            if known:gaps=tuple(x for x in gaps if x!=belt.GAP);complete=not gaps
        if self.remaining:
            if f.done or not f.state.vector[7]:self.remaining=0
            elif not any(f.supported_actions):
                gaps=tuple(dict.fromkeys((*gaps,UNBOUND_WAIT)));complete=False
            else:
                if self.remaining==1:
                    bits=[False]*WIDTH;gaps=();complete=True
                bits[WAIT]=True
        bits=tuple(bits);self.slots=slots
        self.public=replace(f,state=replace(f.state,vector=f.state.vector+(self.remaining,),state_version=f.state.state_version+TAG),
                            action_version=f.action_version+TAG,supported_actions=bits,policy_mask=bits if complete and not gaps else None,action_gaps=gaps)
        return self.public
    def reset(self,*args,**kwargs):
        with self.lock:
            self.remaining=0
            return self._project(self.delegate.reset(*args,**kwargs))
    def reset_fixture(self,*args,**kwargs):
        with self.lock:
            self.remaining=0
            return self._project(self.delegate.reset_fixture(*args,**kwargs))
    def from_storage(self,action):
        if action==WAIT or self.public is not None and action-70 in self.slots:return action
        route=getattr(self.delegate,'from_storage',None)
        return route(action) if route else action
    def real_action_mask(self,*,frame_id):
        with self.lock:
            if self.public is None or self.public.frame_id!=frame_id:raise StaleFrameError('Expired smoke clock')
            return self.public.policy_mask
    def _advance(self,aid):
        return self.delegate.step(aid,frame_id=self.original.frame_id,action_version=self.original.action_version)
    def step(self,action_id,*,frame_id,action_version,elapsed_ticks=1):
        with self.lock:
            f=self.public
            if f is None or f.frame_id!=frame_id:raise StaleFrameError('Expired escape frame')
            if f.action_version!=action_version:raise InterfaceMismatch('Unexpected action version')
            if (isinstance(action_id,bool) or not isinstance(action_id,Integral) or not 0<=action_id<WIDTH
                or not f.supported_actions[action_id]):raise UnverifiedSemanticsError('Action is not available in this escape phase')
            if type(elapsed_ticks) is not int or elapsed_ticks<1:raise ValueError('Elapsed ticks must be a positive integer')
            if action_id==WAIT:
                # Enclosing historical sessions recognize only their own actions. Intercept one verified
                # dispatch at the engine; no card, potion, confirm or end-turn action is executed.
                proxy=next((i for i in (172,170,*range(len(self.original.supported_actions))) if self.original.supported_actions[i]),None)
                if proxy is None:raise UnverifiedSemanticsError('No verified parent dispatch for the timed transition')
                self.waiting=True;self.did_wait=False
                try:out=self._advance(proxy)
                finally:self.waiting=False
                if not self.did_wait or out.state.vector[7] or out.engine_steps!=f.engine_steps+1:
                    raise InterfaceMismatch('Wait failed to settle exactly once')
                self.remaining=0
            elif action_id-70 in self.slots:
                slot=action_id-70
                out=self._advance(105+slot)
                env=self.engine._source._env
                if out.engine_steps!=f.engine_steps+1 or out.state.vector[17+slot]:raise InterfaceMismatch('Original smoke slot did not clear')
                reader().mark(env,out.engine_steps,slot)
                self.remaining=INITIAL_TICKS
            else:
                if self.remaining and elapsed_ticks>=self.remaining:
                    raise UnverifiedSemanticsError('Escape expires before this input; use the wait action')
                out=self._advance(action_id)
                if self.remaining:self.remaining-=elapsed_ticks
            return self._project(out)

def attach(owner,engine):return TimedEscape(owner,engine)
