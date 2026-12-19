"""Publish the compact grid, checked effect queue, and the exact parent view used by upstream audits."""
from dataclasses import dataclass,fields,replace
from functools import lru_cache
from hashlib import sha256
from types import SimpleNamespace
from experiments.reward_ui_adapter.model_env import ModelFrame
from ...bonfire_offerings import Session
from ...oracles.step_checks import mismatch
from ..registered_dagger_roster import integration
from . import source,memory
TAG='+physical-liquid-and-smith-inventory-v1'
FILES=('edition.py','memory.py','queued.cpp','smith.py','../registered_dagger_roster/integration.py','../../liquid_memories/single/session.py','../campfire_inventory/session.py','../registered_hand_bottle_rules/bark/souls.cpp','../registered_hand_bottle_rules/bark/souls.py')
@dataclass(frozen=True)
class State(ModelFrame):
    picker_parent:object=None
    shown_effects:tuple=()
    snake_roster:object=None
class Public(Session):
    def project(self,raw):
        f=memory.project_queue(raw,self.engine);q=tuple((j,f.state.vector[j]) for j in range(memory.START,memory.START+50) if f.state.vector[j]!=raw.state.vector[j]);vv={k.name:getattr(f,k.name) for k in fields(ModelFrame)};vv['state']=replace(f.state,state_version=f.state.state_version+TAG)
        return State(**vv,picker_parent=raw,shown_effects=q,snake_roster=getattr(raw,'snake_roster',None))

def wrap(base):
    old=base.interface_signature()
    def make_engine(**kw):return memory.install(base.make_engine(**kw))
    def make_session(engine=None):
        e=make_engine() if engine is None else memory.install(engine);return Public(base.make_session(e),e)
    @lru_cache
    def signature():
        h=sha256()
        for n in FILES:h.update(n.encode());h.update(sha256((source.HERE/n).read_bytes()).digest())
        pin=lambda v:sha256(v.encode()+h.digest()).hexdigest()
        return replace(old,state_version=old.state_version+TAG,state_sha256=pin(old.state_sha256),state_decoder_sha256=pin(old.state_decoder_sha256),action_source_sha256=pin(old.action_source_sha256),action_adapter_version=old.action_adapter_version+TAG)
    def frame(f):
        b=f.picker_parent;errors=list(base.checks.audit_frame(b));v=list(b.state.vector)
        for j,code in f.shown_effects:
            if not memory.START<=j<memory.START+50 or v[j] or memory.POT.get(code//6) not in memory.NAMES:errors.append(mismatch('original_grid_queue','known original bottle and slot',(j,code)))
            else:v[j]=code
        if tuple(v)!=f.state.vector or f.supported_actions!=b.supported_actions:errors.append(mismatch('original_grid_projection','same parent and pending bottle',f.page))
        return errors
    def transition(b,a,n):return base.checks.audit_transition(b.picker_parent,a,n.picker_parent)
    return SimpleNamespace(__name__=base.__name__+'.liquid_grid',__file__=__file__,parent_edition=base,make_engine=make_engine,make_session=make_session,interface_signature=signature,checks=SimpleNamespace(audit_frame=frame,audit_transition=transition))
runtime=wrap(source.parent);parent_edition=source.parent
make_engine,make_session=runtime.make_engine,runtime.make_session
interface_signature,checks=runtime.interface_signature,runtime.checks
geometry=integration.geometry_for(runtime,source.parent.geometry)
SilentA20=integration.gym_for(runtime,source.parent.SilentA20)
