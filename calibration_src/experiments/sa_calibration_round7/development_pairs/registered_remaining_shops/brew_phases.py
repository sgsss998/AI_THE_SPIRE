"""At the merchant the two original bottle effects settle together one game update after the drink."""
from dataclasses import dataclass,fields,replace
from functools import lru_cache
from numbers import Integral
from hashlib import sha256
from types import SimpleNamespace
from uuid import uuid4
from silent_env.runtime import StaleFrameError,UnverifiedSemanticsError
from silent_env.interface import InterfaceMismatch
from experiments.reward_ui_adapter.model_env import ModelFrame
from ...bonfire_offerings import Session
from ...ordinary_pairs.brew.session import START,GRANT
from ...oracles.step_checks import mismatch
from . import brew,brew_candidate,source

TAG='+merchant-pending-potion-grants-v1'
@dataclass(frozen=True)
class Frame(ModelFrame):
    merchant_parent:object=None
    arrivals:tuple=()
    def __getattr__(self,key):
        if key.startswith('_') or key=='merchant_parent':raise AttributeError(key)
        return getattr(self.merchant_parent,key)

def project(f,arrivals):
    v=f.state.vector;rights=f.supported_actions
    if not arrivals:return v,rights,f.policy_mask
    if (f.page not in brew.PAGES or f.action_gaps or f.policy_mask!=rights or rights[223] or tuple(v[17:19])!=arrivals
            or any(v[START:START+50]) or not all(rights[j] for j in (105,106)) or any(rights[70:75])):
        raise InterfaceMismatch('A pending merchant potion overlaps a different command or effect')
    values=list(v);values[17:19]=[0,0];values[START:START+2]=[GRANT+k for k in arrivals]
    bits=tuple(i==223 or bit and i not in (105,106) for i,bit in enumerate(rights))
    return tuple(values),bits,bits

class Public(Session):
    def project(self,f,arrivals=()):
        v,rights,mask=project(f,arrivals)
        values={a.name:getattr(f,a.name) for a in fields(ModelFrame)}
        values.update(state=replace(f.state,vector=v,state_version=f.state.state_version+TAG),
                      action_version=f.action_version+TAG,supported_actions=rights,policy_mask=mask)
        self.public=Frame(**values,merchant_parent=f,arrivals=arrivals)
        return self.public
    def real_action_mask(self,*,frame_id):
        if self.public.frame_id!=frame_id:raise StaleFrameError('Expired shop frame')
        return self.public.policy_mask
    def step(self,action_id,*,frame_id,action_version,**kwargs):
        with self._lock:
            f=self.public
            if frame_id!=f.frame_id:raise StaleFrameError('Expired purge selection')
            if action_version!=f.action_version:raise InterfaceMismatch('Different merchant potion contract')
            if isinstance(action_id,bool) or not isinstance(action_id,Integral) or not 0<=action_id<len(f.supported_actions) or not f.supported_actions[action_id]:
                raise UnverifiedSemanticsError('Unavailable merchant command')
            if action_id==223 and f.arrivals:
                self.public=replace(self.project(f.merchant_parent),frame_id=uuid4().hex)
                return self.public
            old=f.merchant_parent;before=getattr(self.engine,'_r7_brew_result',None)
            n=self.delegate.step(action_id,frame_id=old.frame_id,action_version=old.action_version,**kwargs)
            new=getattr(self.engine,'_r7_brew_result',None)
            if action_id==70 and f.page in brew.PAGES and new is not before and new and new[0] is self.engine._source._current:
                return self.project(n,new[1])
            return self.project(n)

def wrap(base):
    parent=brew_candidate.wrap(base)
    @lru_cache
    def signature():
        old=parent.interface_signature();local=sha256((source.HERE/'brew_phases.py').read_bytes()).digest()
        def pin(s):return sha256(s.encode()+local).hexdigest()
        return replace(old,state_version=old.state_version+TAG,state_sha256=pin(old.state_sha256),state_decoder_sha256=pin(old.state_decoder_sha256),
                       action_version=old.action_version+TAG,action_coordinates=old.action_coordinates+TAG,action_contract_sha256=pin(old.action_contract_sha256),
                       action_source_sha256=pin(old.action_source_sha256),action_adapter_version=old.action_adapter_version+TAG)
    def make(e=None):
        e=parent.make_engine() if e is None else e
        return Public(parent.make_session(e),e)
    def check(f):
        p=f.merchant_parent;issues=list(parent.checks.audit_frame(p))
        if project(p,f.arrivals)!=(f.state.vector,f.supported_actions,f.policy_mask) or f.action_gaps!=p.action_gaps:
            issues.append(mismatch('merchant potion grants and grid controls','recorded ordered effects',f.page))
        return issues
    def transition(b,a,n):
        if a==223 and b.arrivals:
            if n.merchant_parent is b.merchant_parent and n.frame_id!=b.frame_id and not n.arrivals and n.engine_steps==b.engine_steps:return []
            return [mismatch('merchant potion arrival','same grid and both occupied slots',a)]
        return parent.checks.audit_transition(b.merchant_parent,a,n.merchant_parent)
    return SimpleNamespace(__name__=__name__,__file__=__file__,make_engine=parent.make_engine,make_session=make,interface_signature=signature,
                           parent_edition=base,checks=SimpleNamespace(audit_frame=check,audit_transition=transition))
