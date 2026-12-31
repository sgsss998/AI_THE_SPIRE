"""An independently selectable rules revision on the signed discovery edition."""
from dataclasses import replace
from functools import lru_cache
from types import SimpleNamespace
from ...bonfire_offerings import Session
from ...opening_inventory import version
from ..joint_discovery_replay import core_entry as parent
from .rule import install

TAG='+eviscerate-curl-up-v1'
def strip(f):
    if f.state.state_version.count(TAG)!=1:raise ValueError('Unregistered louse rule')
    return replace(f,state=replace(f.state,state_version=f.state.state_version.replace(TAG,'')))
class Public(Session):
    def project(self,f):return replace(f,state=replace(f.state,state_version=f.state.state_version+TAG))
def make_engine(**options):return install(parent.make_engine(**options))
def make_session(engine=None):
    e=make_engine() if engine is None else install(engine)
    return Public(parent.make_session(e),e)
@lru_cache
def interface_signature():
    return version(parent.interface_signature(),make_session,TAG,tuple(
        'development_pairs/louse_eviscerate/'+f for f in ('core_entry.py','rule.py','settle.cpp','edition.py','panache_entry.py','process_entry.py','map_entry.py')))
def frame(f):return parent.checks.audit_frame(strip(f))
def transition(b,a,f):return parent.checks.audit_transition(strip(b),a,strip(f))
checks=SimpleNamespace(audit_frame=frame,audit_transition=transition)
