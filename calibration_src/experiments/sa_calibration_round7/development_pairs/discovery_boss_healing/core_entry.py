from dataclasses import replace
from functools import lru_cache
from types import SimpleNamespace
from ...bonfire_offerings import Session
from ...opening_inventory import version
from ..joint_discovery_replay import core_entry as parent
from . import session
TAG='+verified-offers-before-orbs-with-toy-heal-v1'
def strip(f):
    if f.state.state_version.count(TAG)!=1:raise ValueError('Unregistered offer receipt')
    return replace(f,state=replace(f.state,state_version=f.state.state_version.replace(TAG,'')))
def wrap(base):
    class Public(Session):
        def project(self,f):return replace(f,state=replace(f.state,state_version=f.state.state_version+TAG))
    def make_session(engine=None):
        e=base.make_engine() if engine is None else engine
        return Public(session.attach(base.make_session(e)),e)
    @lru_cache
    def signature():
        return version(base.interface_signature(),make_session,TAG,tuple('development_pairs/discovery_boss_healing/'+n for n in ('core_entry.py','session.py','healing.cpp')))
    def transition(b,a,f):return base.checks.audit_transition(strip(b),a,strip(f))
    return SimpleNamespace(make_engine=base.make_engine,make_session=make_session,interface_signature=signature,
        checks=SimpleNamespace(audit_frame=lambda f:base.checks.audit_frame(strip(f)),audit_transition=transition))
core=wrap(parent)
make_engine=core.make_engine
make_session=core.make_session
interface_signature=core.interface_signature
checks=core.checks
