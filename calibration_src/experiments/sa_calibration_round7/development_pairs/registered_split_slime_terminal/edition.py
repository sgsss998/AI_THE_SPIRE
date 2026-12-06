"""Keep physical positions at a lethal split-boss turn and allow the slain medium slime to finish fading."""
from dataclasses import dataclass,fields,replace
from functools import lru_cache
from hashlib import sha256
from numbers import Integral
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4
from silent_env.runtime import StaleFrameError,UnverifiedSemanticsError
from silent_env.interface import InterfaceMismatch
from experiments.reward_ui_adapter.model_env import ModelFrame
from ...bonfire_offerings import Session
from ...oracles.step_checks import mismatch
from ..registered_dagger_roster import integration
from ..registered_courier_and_combat_rewards import edition as base
from . import roster

TAG='+lethal-seven-slime-roster-v1'
HERE=Path(__file__).resolve().parent

@dataclass(frozen=True)
class Frame(ModelFrame):
    slime_parent:object=None
    corpse:object=None
    faded:bool=False
    final_rows:tuple=()
    last_live:object=None
    def __getattr__(self,key):
        if key.startswith('_') or key=='slime_parent':raise AttributeError(key)
        return getattr(self.slime_parent,key)

def values(f,corpse,faded,last=(),before=None):
    v=f.state.vector;rights=f.supported_actions;mask=f.policy_mask
    if corpse and corpse.matches(f):
        if faded:
            i=roster.OFFSETS[2]+10
            v=v[:i]+(0,)*42+v[i+42:]
        elif mask==rights and not f.action_gaps:
            if rights[223]:raise InterfaceMismatch('Elapsed time already has a different physical effect')
            mask=rights=tuple(x or j==223 for j,x in enumerate(rights))
    if last:v=roster.project_terminal(before,f,last)
    return v,rights,mask

class Public(Session):
    def project(self,f,corpse=None,faded=False,ordered=(),before=None):
        v,rights,mask=values(f,corpse,faded,ordered,before)
        data={a.name:getattr(f,a.name) for a in fields(ModelFrame)}
        data.update(state=replace(f.state,vector=v,state_version=f.state.state_version+TAG),
                    action_version=f.action_version+TAG,supported_actions=rights,policy_mask=mask)
        self.public=Frame(**data,slime_parent=f,corpse=corpse,faded=faded,final_rows=ordered,last_live=before)
        return self.public
    def real_action_mask(self,*,frame_id):
        if self.public.frame_id!=frame_id:raise StaleFrameError('The slime decision changed')
        return self.public.policy_mask
    def step(self,action_id,*,frame_id,action_version,**kw):
        with self._lock:
            f=self.public
            if frame_id!=f.frame_id:raise StaleFrameError('The slime decision changed')
            if action_version!=f.action_version:raise InterfaceMismatch('Different slime contract')
            if isinstance(action_id,bool) or not isinstance(action_id,Integral) or not 0<=action_id<len(f.supported_actions) or not f.supported_actions[action_id]:
                raise UnverifiedSemanticsError('Unavailable action')
            raw=f.slime_parent
            if action_id==223 and f.corpse and not f.faded and f.corpse.matches(raw):
                self.public=replace(self.project(raw,f.corpse,True),frame_id=uuid4().hex)
                return self.public
            n=self.delegate.step(action_id,frame_id=raw.frame_id,action_version=raw.action_version,**kw)
            ordered=()
            if action_id==170 and n.done and roster.active(f) and f.state.vector[1770]==7:
                w=roster.family.r3.ordinary.observer().inspect(self.engine._source._env)
                ordered=roster.last_turn(f,action_id,n,w) or ()
            if f.corpse and f.corpse.matches(n):return self.project(n,f.corpse,True)
            c=roster.new_corpse(self.engine,raw,action_id,n) if 30<=action_id<40 else None
            return self.project(n,c,False,ordered,f if ordered else None)

def wrap(parent):
    old=parent.interface_signature()
    @lru_cache
    def signature():
        sources=sha256()
        for p in (HERE/'edition.py',HERE/'roster.py',HERE.parent.parent/'double_split/session.py'):
            sources.update(sha256(p.read_bytes()).digest())
        def pin(s):return sha256(s.encode()+sources.digest()).hexdigest()
        return replace(old,state_version=old.state_version+TAG,state_sha256=pin(old.state_sha256),state_decoder_sha256=pin(old.state_decoder_sha256),
                       action_version=old.action_version+TAG,action_coordinates=old.action_coordinates+TAG,
                       action_contract_sha256=pin(old.action_contract_sha256),action_source_sha256=pin(old.action_source_sha256),action_adapter_version=old.action_adapter_version+TAG)
    def make(e=None):
        e=parent.make_engine() if e is None else e
        return Public(parent.make_session(e),e)
    def frame(f):
        original=f.slime_parent;issues=list(parent.checks.audit_frame(original))
        v,rights,mask=values(original,f.corpse,f.faded,f.final_rows,f.last_live)
        if (f.state.vector,f.supported_actions,f.policy_mask,f.action_gaps)!=(v,rights,mask,original.action_gaps):
            issues.append(mismatch('seven physical slime positions and commands','certified projection',f.page))
        return issues
    def transition(b,a,n):
        if a==223 and b.corpse and not b.faded and b.corpse.matches(b.slime_parent):
            if (n.slime_parent is b.slime_parent and n.frame_id!=b.frame_id and n.faded and n.corpse==b.corpse
                    and n.engine_steps==b.engine_steps and not n.supported_actions[223]):return []
            return [mismatch('settled original slime animation','same physical frame and cleared powers',a)]
        return parent.checks.audit_transition(b.slime_parent,a,n.slime_parent)
    return SimpleNamespace(make_engine=parent.make_engine,make_session=make,interface_signature=signature,parent_edition=parent,
                    checks=SimpleNamespace(audit_frame=frame,audit_transition=transition),__name__=__name__,__file__=__file__)
runtime=wrap(base)
make_engine,make_session,interface_signature,checks=runtime.make_engine,runtime.make_session,runtime.interface_signature,runtime.checks
geometry=integration.geometry_for(runtime,base.geometry);SilentA20=integration.gym_for(runtime,base.SilentA20)
