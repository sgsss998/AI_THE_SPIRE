from dataclasses import replace
from functools import lru_cache
from types import SimpleNamespace
from ...bonfire_offerings import Session
from ...opening_inventory import version
from . import session

TAG='+verified-thorns-sibling-split-v1'
SOURCES=('development_pairs/joint_death_cases/candidate.py','development_pairs/joint_death_cases/session.py',
         'development_pairs/gremlin_thieves/probe.py','ordinary_pairs/child_split.py','dome/descendants.py')

def wrap(parent):
    class Public(Session):
        def project(self,f):return replace(f,state=replace(f.state,state_version=f.state.state_version+TAG))
    def make_session(engine=None):
        e=parent.make_engine() if engine is None else engine
        return Public(session.attach(parent.make_session(e),e),e)
    def old(f):
        if f.state.state_version.count(TAG)!=1:raise ValueError('Unexpected split version')
        return replace(f,state=replace(f.state,state_version=f.state.state_version.replace(TAG,'')))
    @lru_cache
    def signature():return version(parent.interface_signature(),make_session,TAG,SOURCES)
    checks=SimpleNamespace(audit_frame=lambda f:parent.checks.audit_frame(old(f)),
                           audit_transition=lambda b,a,f:parent.checks.audit_transition(old(b),a,old(f)))
    return SimpleNamespace(__name__=parent.__name__+'.thorns_split',make_engine=parent.make_engine,
                           make_session=make_session,checks=checks,interface_signature=signature)
