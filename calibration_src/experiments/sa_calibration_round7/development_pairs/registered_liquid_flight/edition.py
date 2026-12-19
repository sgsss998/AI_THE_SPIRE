"""Register fast and waited Liquid Memories decisions on the public S3657/A224 game contract."""
from dataclasses import dataclass,fields,replace
from functools import lru_cache
from hashlib import sha256
from numbers import Integral
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4
from experiments.reward_ui_adapter.model_env import ModelFrame
from silent_env.interface import InterfaceMismatch
from silent_env.runtime import StaleFrameError,UnverifiedSemanticsError
from ...bonfire_offerings import Session
from ..registered_liquid_return_family import edition as parent,session as family
from ..registered_hand_bottle_rules.bark import souls
from . import engine

TAG='+physical-single-memory-discard-flight-v1'
HERE=Path(__file__).resolve().parent
FILES=('edition.py','engine.py','geometry.py','gym_env.py','../registered_hand_bottle_rules/bark/souls.py','../registered_hand_bottle_rules/bark/souls.cpp')
@dataclass(frozen=True)
class State(ModelFrame):
    parent_frame:object=None
    pending:tuple=()
    landed:bool=False
    snake_roster:object=None

class Public(Session):
    def __init__(self,owner,e):
        super().__init__(owner,e)
        self.public=None;self.pending=()
        engine.attach(owner,e)

    def show(self,raw,wait=False):
        ids=self.pending
        bits=raw.supported_actions;mask=raw.policy_mask;v=raw.state.vector
        if ids or wait:
            if raw.action_gaps or raw.policy_mask!=bits or bits[souls.WAIT]:raise InterfaceMismatch('Occupied wait action')
            v=souls.encode(v,ids)
            if ids:bits=(*bits[:souls.WAIT],True,*bits[souls.WAIT+1:]);mask=bits
        values={k.name:getattr(raw,k.name) for k in fields(ModelFrame)}
        values.update(frame_id=str(uuid4()) if wait else raw.frame_id,
                      state=replace(raw.state,vector=v,state_version=raw.state.state_version+TAG),
                      supported_actions=bits,policy_mask=mask,action_version=raw.action_version+TAG)
        self.public=State(**values,parent_frame=raw,pending=ids,landed=wait and not ids,snake_roster=getattr(raw,'snake_roster',None))
        return self.public

    def project(self,f):
        self.pending=();self.engine._pending_single_souls=()
        return self.show(f)

    def real_action_mask(self,*,frame_id):
        with self._lock:
            if self.public is None or self.public.frame_id!=frame_id:raise StaleFrameError('Expired single memory frame')
            return self.public.policy_mask

    def step(self,a,*,frame_id,action_version):
        with self._lock:
            old=self.public
            if old is None or old.frame_id!=frame_id:raise StaleFrameError('Stale single memory flight')
            if old.action_version!=action_version:raise InterfaceMismatch('Wrong signed action version')
            if isinstance(a,bool) or not isinstance(a,Integral) or not 0<=a<len(old.supported_actions) or not old.supported_actions[a]:raise UnverifiedSemanticsError('Unsupported public action')
            base=old.parent_frame;e=self.engine
            if a==souls.WAIT and self.pending:
                self.pending=souls.wait_next(self.pending);e._pending_single_souls=self.pending
                return self.show(base,True)
            latest=self.pending
            check=(10<=a<60 and base.page=='DELEGATED' and base.state.vector[5:8]==(20,9,1) and family.memory.POTION in base.state.vector[17:22])
            inventory=family.memory.objects(e._source._env) if check else None
            f=self.delegate.step(a,frame_id=base.frame_id,action_version=base.action_version)
            if check:self.pending=engine.lethal_discard(base,f,a,*inventory,e)
            elif latest and 70<=a<75 and f.page==family.memory.PAGE and not f.action_gaps:self.pending=latest
            else:self.pending=()
            e._pending_single_souls=self.pending
            return self.show(f)

def wrap(base):
    old=base.interface_signature()
    if old.observation_dimension!=3657 or old.actions!=224 or TAG in old.action_version:raise InterfaceMismatch('Expected registered full geometry')
    def make_engine(**kw):return engine.install(base.make_engine(**kw))
    def make_session(e=None):
        e=make_engine() if e is None else engine.install(e)
        return Public(base.make_session(e),e)
    @lru_cache
    def signature():
        h=sha256()
        for n in FILES:h.update(n.encode());h.update(sha256((HERE/n).read_bytes()).digest())
        def pin(s):return sha256(s.encode()+h.digest()).hexdigest()
        return replace(old,state_version=old.state_version+TAG,state_sha256=pin(old.state_sha256),state_decoder_sha256=pin(old.state_decoder_sha256),
                       action_version=old.action_version+TAG,action_adapter_version=old.action_adapter_version+TAG,action_coordinates=old.action_coordinates+TAG,
                       action_contract_sha256=pin(old.action_contract_sha256),action_source_sha256=pin(old.action_source_sha256))
    def frame(f):
        previous=f.parent_frame;gaps=list(base.checks.audit_frame(previous))
        if f.pending:
            if souls.decode(f.state.vector)!=(f.pending,-1) or not f.supported_actions[souls.WAIT] or f.policy_mask!=f.supported_actions:gaps.append('incorrect single memory flight encoding')
        elif f.landed:
            if souls.decode(f.state.vector)!=((),-1) or f.supported_actions!=previous.supported_actions:gaps.append('incorrect completed card-landing receipt')
        elif f.state.vector!=previous.state.vector or f.supported_actions!=previous.supported_actions:gaps.append('inactive flight changed parent state')
        return gaps
    def transition(b,a,f):
        if a==souls.WAIT and b.pending:
            return [] if (b.parent_frame is f.parent_frame and f.pending==souls.wait_next(b.pending) and f.frame_id!=b.frame_id) else ['wait changed game state']
        return base.checks.audit_transition(b.parent_frame,a,f.parent_frame)
    return SimpleNamespace(__name__=base.__name__+'.single_flight',__file__=__file__,parent_edition=base,make_engine=make_engine,make_session=make_session,
                           interface_signature=signature,checks=SimpleNamespace(audit_frame=frame,audit_transition=transition))

runtime=wrap(parent)
make_engine=runtime.make_engine
make_session=runtime.make_session
interface_signature=runtime.interface_signature
checks=runtime.checks
parent_edition=parent
