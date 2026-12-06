"""Expose elapsed original time while a slain Fungi Beast still displays its powers."""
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
from ..registered_rewards_and_guardian.composition import compose
from ..registered_book_and_event_transforms import edition as base
from . import clock

TAG='+observable-fungus-death-clock-v1'
HERE=Path(__file__).resolve().parent

@dataclass(frozen=True)
class Frame(ModelFrame):
    timed_parent:object=None
    fungus_clock:object=None
    def __getattr__(self,name):
        if name=='timed_parent' or name.startswith('_'):raise AttributeError(name)
        return getattr(self.timed_parent,name)

def values(parent,phase):
    v=parent.state.vector;bits=parent.supported_actions
    if phase is None:return v,bits,parent.policy_mask
    if not clock.carries(phase,parent) or bits[223]:raise InterfaceMismatch('Fungus timer lost its physical source')
    if phase.settled:
        i=phase.offset()+10
        return v[:i]+(0,)*42+v[i+42:],bits,parent.policy_mask
    rights=tuple(i==223 or bit for i,bit in enumerate(bits))
    return v,rights,rights

class Public(Session):
    def project(self,parent,phase=None):
        v,bits,mask=values(parent,phase)
        data={field.name:getattr(parent,field.name) for field in fields(ModelFrame)}
        data.update(state=replace(parent.state,vector=v,state_version=parent.state.state_version+TAG),
            action_version=parent.action_version+TAG,supported_actions=bits,policy_mask=mask)
        self.public=Frame(**data,timed_parent=parent,fungus_clock=phase)
        return self.public
    def real_action_mask(self,*,frame_id):
        if self.public.frame_id!=frame_id:raise StaleFrameError('Expired actor or card selection')
        return self.public.policy_mask
    def step(self,a,*,frame_id,action_version,**kw):
        with self._lock:
            f=self.public
            if frame_id!=f.frame_id:raise StaleFrameError('Expired actor or card selection')
            if action_version!=f.action_version:raise InterfaceMismatch('Different fungus-clock contract')
            if isinstance(a,bool) or not isinstance(a,Integral) or not 0<=a<len(f.supported_actions) or not f.supported_actions[a]:
                raise UnverifiedSemanticsError('Unavailable clock or player input')
            mark=f.fungus_clock;parent=f.timed_parent
            if a==223 and mark is not None and not mark.settled:
                self.public=replace(self.project(parent,replace(mark,settled=True)),frame_id=uuid4().hex)
                return self.public
            n=self.delegate.step(a,frame_id=parent.frame_id,action_version=parent.action_version,**kw)
            if not (mark and clock.carries(mark,n)):
                mark=clock.observed(self.engine,parent,a,n) if 10<=a<20 else None
            return self.project(n,mark)

def wrap(parent):
    @lru_cache
    def signature():
        old=parent.interface_signature()
        paths=(HERE/'edition.py',HERE/'clock.py',HERE.parent/'registered_battle_offer_belt/spores.py')
        sources=b''.join(sha256(p.read_bytes()).digest() for p in paths)
        def pin(value):return sha256(value.encode()+sources).hexdigest()
        return replace(old,state_version=old.state_version+TAG,state_sha256=pin(old.state_sha256),state_decoder_sha256=pin(old.state_decoder_sha256),
            action_version=old.action_version+TAG,action_coordinates=old.action_coordinates+TAG,
            action_contract_sha256=pin(old.action_contract_sha256),action_source_sha256=pin(old.action_source_sha256),action_adapter_version=old.action_adapter_version+TAG)
    def make(engine=None):
        engine=parent.make_engine() if engine is None else engine
        return Public(parent.make_session(engine),engine)
    def frame(f):
        p=f.timed_parent;issues=list(parent.checks.audit_frame(p))
        if (f.state.vector,f.supported_actions,f.policy_mask)!=values(p,f.fungus_clock) or p.action_gaps!=f.action_gaps:
            issues.append(mismatch('dead Fungi power timer', 'current actor, cards and wait button', f.page))
        return issues
    def transition(b,a,n):
        if a==223 and b.fungus_clock and not b.fungus_clock.settled:
            if (n.timed_parent is b.timed_parent and n.frame_id!=b.frame_id and n.fungus_clock==replace(b.fungus_clock,settled=True)
                and n.engine_steps==b.engine_steps and not n.supported_actions[223]):return []
            return [mismatch('wait without a combat input','same physical cards and cleared corpse',a)]
        return parent.checks.audit_transition(b.timed_parent,a,n.timed_parent)
    return SimpleNamespace(__name__=__name__,__file__=__file__,parent_edition=parent,make_engine=parent.make_engine,
                make_session=make,interface_signature=signature,checks=SimpleNamespace(audit_frame=frame,audit_transition=transition))

runtime,geometry,SilentA20=compose(base,(wrap,))
make_engine,make_session=runtime.make_engine,runtime.make_session
interface_signature,checks=runtime.interface_signature,runtime.checks
