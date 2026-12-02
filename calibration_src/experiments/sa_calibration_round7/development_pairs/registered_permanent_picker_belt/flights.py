"""Publish original discard flights created by a verified play or confirmed single-card discard."""
from dataclasses import dataclass,fields,replace
from functools import lru_cache
from hashlib import sha256
from numbers import Integral
from types import SimpleNamespace
from uuid import uuid4
from experiments.reward_ui_adapter.model_env import ModelFrame
from silent_env.interface import InterfaceMismatch
from silent_env.runtime import StaleFrameError,UnverifiedSemanticsError
from ...bonfire_offerings import Session
from ...oracles.step_checks import mismatch
from ..registered_hand_bottle_rules.bark import souls
from . import memory,source
TAG='+liquid-grid-original-discard-landings-v1'
# Moves independently observed with their last played physical card still in the discard animation.
PLAYED=memory.TRACED_DISCARDS
FILES=('flights.py','memory.py','queued.cpp','complete.py','receipts.py','../registered_hand_bottle_rules/bark/souls.py','../registered_hand_bottle_rules/bark/souls.cpp','../registered_dagger_roster/integration.py')
@dataclass(frozen=True)
class State(ModelFrame):
    grid_clock_parent:object=None
    grid_clock:tuple=()
    after_wait:bool=False
    snake_roster:object=None

def two(v):
    names={memory.POT.get(k) for k in v[17:19] if k};return v[16]==2 and len(names)==2 and 'LIQUID_MEMORIES' in names and bool((names-{'LIQUID_MEMORIES'})&memory.NAMES) and not {memory.REL.get(k) for k in v[32:112:2] if k}-memory.RELICS

class Public(Session):
    def __init__(self,child,e):
        super().__init__(child,e);self.pending=();self.cast=None
    def reset(self,*a,**kw):
        self.cast=None;self.pending=();self.engine._memory_live_flights=();return super().reset(*a,**kw)
    def project(self,f,settled=False):
        v=f.state.vector;bits=f.supported_actions;m=f.policy_mask;ids=self.pending
        if ids or settled:
            if f.done or not v[7] or f.action_gaps or m!=bits or bits[223] or any(v[souls.START:souls.START+106]):raise InterfaceMismatch('Occupied original discard-animation field')
            v=souls.encode(v,ids);bits=tuple(k or j==223 and bool(ids) for j,k in enumerate(bits));m=bits
        fields0={k.name:getattr(f,k.name) for k in fields(ModelFrame)};fields0.update(state=replace(f.state,vector=v,state_version=f.state.state_version+TAG),action_version=f.action_version+TAG,supported_actions=bits,policy_mask=m)
        self.public=State(**fields0,grid_clock_parent=f,grid_clock=ids,after_wait=settled,snake_roster=getattr(f,'snake_roster',None));return self.public
    def real_action_mask(self,*,frame_id):
        if self.public.frame_id!=frame_id:raise StaleFrameError('Expired memory-flight menu')
        return self.public.policy_mask
    def step(self,a,*,frame_id,action_version,**kw):
        with self._lock:
            f=self.public;prior=f.grid_clock_parent;e=self.engine;v=prior.state.vector;env=e._source._env
            if f.frame_id!=frame_id:raise StaleFrameError('Expired original memory animation')
            if f.action_version!=action_version:raise InterfaceMismatch('Wrong discard-flight contract')
            if isinstance(a,bool) or not isinstance(a,Integral) or not 0<=a<len(f.supported_actions) or not f.supported_actions[a]:raise UnverifiedSemanticsError('Absent original memory operation')
            if self.pending and a==souls.WAIT:
                self.pending=souls.wait_next(self.pending);e._memory_live_flights=self.pending
                out=self.project(prior,True);self.public=replace(out,frame_id=uuid4().hex);return self.public
            old=self.pending;probe=None
            if v[7] and not prior.done and not prior.action_gaps and not any(v[souls.START:souls.START+106]):
                if prior.page=='DELEGATED' and v[905]==1 and two(v) and 0<=a<60:
                    hand,discard=memory.single.objects(env);slot=a%10
                    if slot<len(hand):probe=('play',hand[slot],discard)
                elif prior.page=='DELEGATED' and v[905]==2 and a==172 and self.cast is not None:
                    raw=e._raw;menu=raw.hand_order
                    if raw.choice_metadata['selection']['task_name']=='DISCARD' and menu.active and len(menu.selected)==1:
                        hand,discard=memory.single.objects(env);probe=('confirm',hand[menu.selected[0]],discard)
            out=self.delegate.step(a,frame_id=prior.frame_id,action_version=prior.action_version,**kw);n=out.state.vector
            self.pending=()
            available=(not out.done and n[7] and not out.action_gaps and not any(n[souls.START:souls.START+106]) and not out.supported_actions[223])
            if available and probe:
                method,card,discard=probe;face=e._source._backend.CARD_IDS[card[0]-1];h,pile=memory.single.objects(env)
                if (method=='play' and out.page=='DELEGATED' and n[905]==2 and face=='Acrobatics' and e._raw.choice_metadata['selection']['task_name']=='DISCARD'):
                    self.cast=card[1]
                elif method=='play' and out.page=='DELEGATED' and n[905]==1 and face in PLAYED and two(n) and pile==discard+(card,):
                    self.pending=(card[1],);self.cast=None
                elif method=='confirm' and out.page==memory.single.PAGE and len(pile)==len(discard)+2 and pile[:-2]==discard and (pile[-2][1],pile[-1][1])==(card[1],self.cast):
                    self.pending=souls.from_append(discard,pile);self.cast=None
            elif available and old and out.page==memory.single.PAGE and (prior.page==memory.single.PAGE and (70<=a<100 or 105<=a<110) or prior.page=='DELEGATED' and 70<=a<75):self.pending=old
            if out.page not in ('DELEGATED',memory.single.PAGE) or n[905]!=2:self.cast=None
            e._memory_live_flights=self.pending;return self.project(out)

def wrap(base):
    old=base.interface_signature()
    @lru_cache
    def signature():
        h=sha256()
        for n in FILES:h.update(n.encode());h.update(sha256((source.HERE/n).read_bytes()).digest())
        pin=lambda v:sha256(v.encode()+h.digest()).hexdigest()
        return replace(old,state_version=old.state_version+TAG,state_sha256=pin(old.state_sha256),state_decoder_sha256=pin(old.state_decoder_sha256),action_version=old.action_version+TAG,action_source_sha256=pin(old.action_source_sha256),action_coordinates=old.action_coordinates+TAG,action_adapter_version=old.action_adapter_version+TAG,action_contract_sha256=pin(old.action_contract_sha256))
    def make_session(e=None):
        if e is None:e=base.make_engine()
        return Public(base.make_session(e),e)
    def check(f):
        raw=f.grid_clock_parent;errors=list(base.checks.audit_frame(raw));v=raw.state.vector;bits=raw.supported_actions
        if f.grid_clock or f.after_wait:v=souls.encode(v,f.grid_clock);bits=tuple(b or j==223 and bool(f.grid_clock) for j,b in enumerate(bits))
        if f.state.vector!=v or f.supported_actions!=bits:errors.append(mismatch('original_memory_bottle_clock',(f.grid_clock,223),'visible state or controls differ'))
        return errors
    def step(b,a,n):
        if a==223 and b.grid_clock:
            return [] if n.grid_clock==souls.wait_next(b.grid_clock) and n.grid_clock_parent is b.grid_clock_parent and n.after_wait and b.frame_id!=n.frame_id else [mismatch('original_memory_wait',b.grid_clock,n.grid_clock)]
        return base.checks.audit_transition(b.grid_clock_parent,a,n.grid_clock_parent)
    return SimpleNamespace(__name__=base.__name__+'.picker_flights',__file__=__file__,parent_edition=base,make_engine=base.make_engine,make_session=make_session,interface_signature=signature,checks=SimpleNamespace(audit_frame=check,audit_transition=step))
