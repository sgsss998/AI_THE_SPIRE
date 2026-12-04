from dataclasses import replace
from functools import lru_cache
from types import SimpleNamespace
from ...bonfire_offerings import Session as Projected
from ...opening_inventory import version
from ...deep_state.historical_routes.current.build_paths.late_branches.nightmare_state import full as parent
from . import session as belt

TAG='+r7-liquid-memory-grid-belt-v1'
class Session(Projected):
    def project(self,f):
        f=belt.project(f,self.engine)
        return replace(f,state=replace(f.state,state_version=f.state.state_version+TAG))

def make_engine(**kw):return belt.install(parent.make_engine(**kw))
def make_session(engine=None):
    e=make_engine() if engine is None else engine
    return Session(parent.make_session(e),e)
@lru_cache
def interface_signature():
    return version(parent.interface_signature(),make_session,TAG,tuple('development_pairs/liquid_memory_belt/'+n for n in ('effects.cpp','session.py','candidate.py')))
def trim(f):
    if not f.state.state_version.endswith(TAG):raise ValueError('Expired Liquid Memories version')
    return replace(f,state=replace(f.state,state_version=f.state.state_version.removesuffix(TAG)))
checks=SimpleNamespace(audit_frame=lambda f:parent.checks.audit_frame(trim(f)),
                       audit_transition=lambda b,a,f:parent.checks.audit_transition(trim(b),a,trim(f)))
