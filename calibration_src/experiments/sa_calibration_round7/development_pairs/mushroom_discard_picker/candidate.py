from dataclasses import replace
from functools import lru_cache
from types import SimpleNamespace
from ...bonfire_offerings import Session
from ...opening_inventory import version
from . import session
TAG='+fungal-liquid-memory-grid-v1'
SOURCES=('development_pairs/mushroom_discard_picker/candidate.py','development_pairs/mushroom_discard_picker/session.py',
         'liquid_memories/single/session.py','liquid_memories/single/physical.cpp')
def wrap(parent):
    class Public(Session):
        def project(self,f):return replace(f,state=replace(f.state,state_version=f.state.state_version+TAG))
    def make_session(engine=None):
        e=parent.make_engine() if engine is None else engine
        return Public(session.attach(parent.make_session(e)),e)
    def old(f):
        if f.state.state_version.count(TAG)!=1:raise ValueError('Unregistered memory grid')
        return replace(f,state=replace(f.state,state_version=f.state.state_version.replace(TAG,'')))
    @lru_cache
    def signature():return version(parent.interface_signature(),make_session,TAG,SOURCES)
    checks=SimpleNamespace(audit_frame=lambda f:parent.checks.audit_frame(old(f)),audit_transition=lambda b,a,f:parent.checks.audit_transition(old(b),a,old(f)))
    return SimpleNamespace(__name__=parent.__name__+'.mushroom_memory',make_engine=parent.make_engine,
        make_session=make_session,interface_signature=signature,checks=checks)
