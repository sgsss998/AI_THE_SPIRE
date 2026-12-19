"""Register the original order of fatal Sentry moves and their visible intentions."""
from dataclasses import fields,dataclass,replace
from functools import lru_cache
from types import SimpleNamespace
from experiments.reward_ui_adapter.model_env import ModelFrame
from ...bonfire_offerings import Session
from ...opening_inventory import version
from ...oracles.step_checks import mismatch
from ..registered_book_and_event_transforms import edition as base
from ..registered_rewards_and_guardian.composition import compose
from . import session

FILES=tuple('development_pairs/registered_round22_sentries/'+n for n in ('candidate.py','session.py','settle.cpp'))
TAG='+sentry-fatal-second-beam-v1'

@dataclass(frozen=True)
class Frame(ModelFrame):
    sentry_parent:object=None
    shown_before:tuple=()
    def __getattr__(self,key):
        if key.startswith('_') or key=='sentry_parent':raise AttributeError(key)
        return getattr(self.sentry_parent,key)

def wrap(parent):
    def make_engine(**kwargs):return session.install(parent.make_engine(**kwargs))
    class Public(Session):
        def project(self,f):
            value=session.project(f,self.engine)
            data={k.name:getattr(value,k.name) for k in fields(ModelFrame)}
            data['state']=replace(value.state,state_version=f.state.state_version+TAG)
            return Frame(**data,sentry_parent=f,shown_before=() if value is f else value.state.vector[1000:1003])
    def make(engine=None):
        e=make_engine() if engine is None else session.install(engine)
        return Public(parent.make_session(e),e)
    @lru_cache
    def signature():return version(parent.interface_signature(),make,TAG,FILES)
    def audit(f):
        base=f.sentry_parent
        issues=list(parent.checks.audit_frame(base))
        v=base.state.vector
        if f.shown_before:
            if (not f.done or v[0]>0 or v[993:1149:52]!=(session.SENTRY,)*3 or
                    v[1000]!=1 or v[1052]!=1 or f.shown_before!=(6,0,0)):
                issues.append(mismatch('lethal second beam','first retained its displayed debuff',f.shown_before))
            v=v[:1000]+f.shown_before+v[1003:]
        if f.state.vector!=v or f.supported_actions!=base.supported_actions or f.action_gaps!=base.action_gaps:
            issues.append(mismatch('Sentry terminal vector and commands','same parent with checked display fields',f.page))
        return issues
    def transition(b,a,n):
        issues=list(parent.checks.audit_transition(b.sentry_parent,a,n.sentry_parent))
        if n.shown_before and (a!=170 or n.shown_before!=b.state.vector[1000:1003] or not n.done):
            issues.append(mismatch('Sentry previous intent on fatal hit',b.state.vector[1000:1003],n.shown_before))
        return issues
    return SimpleNamespace(__name__=__name__,__file__=__file__,make_engine=make_engine,make_session=make,
            interface_signature=signature,checks=SimpleNamespace(audit_frame=audit,audit_transition=transition))
runtime,geometry,SilentA20=compose(base,(wrap,))
make_engine,make_session=runtime.make_engine,runtime.make_session
interface_signature,checks=runtime.interface_signature,runtime.checks
