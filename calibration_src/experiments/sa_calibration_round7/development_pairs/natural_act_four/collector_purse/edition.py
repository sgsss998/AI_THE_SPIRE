"""Append only checked boss-loot behavior to the reference edition, preserving vector dimensions."""
from dataclasses import replace
from functools import lru_cache
from types import SimpleNamespace
from ....bonfire_offerings import Session
from ....opening_inventory import version
from ...act_two_registered_grids import edition as base
from . import session
TAG='+collector-passive-purse-v1'
FILES=('development_pairs/natural_act_four/collector_purse/session.py','development_pairs/natural_act_four/collector_purse/edition.py')
def make_engine(**kwargs):return session.install(base.make_engine(**kwargs))
class Public(Session):
    def project(self,f):
        result=session.project(f,self.engine)
        return replace(result,state=replace(result.state,state_version=result.state.state_version+TAG))
def make_session(engine=None):
    e=make_engine() if engine is None else session.install(engine)
    return Public(base.make_session(e),e)
@lru_cache
def interface_signature():return version(base.interface_signature(),make_session,TAG,FILES)
def strip(f):
    name=f.state.state_version
    if not name.endswith(TAG):raise ValueError('Unexpected Collector signature')
    return replace(f,state=replace(f.state,state_version=name.removesuffix(TAG)))
def frame(f):return base.checks.audit_frame(strip(f))
def transition(b,a,f):return base.checks.audit_transition(strip(b),a,strip(f))
checks=SimpleNamespace(audit_frame=frame,audit_transition=transition)
