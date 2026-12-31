from dataclasses import replace
from functools import lru_cache
from types import SimpleNamespace
from ... import timed_inventory as parent
from ...bonfire_offerings import Session as Projection
from ...opening_inventory import version
from . import selection,held,secret_belt,audit
SOURCES=('candidate.py','held.cpp','held.py','secret_belt.py','selection.py','audit.py')

def wrap(base,checks):
    def make_engine(*,neow_curse_timing='settled'):
        engine=base.make_engine(neow_curse_timing=neow_curse_timing)
        return held.install(secret_belt.install(engine))
    class Session(held.Public,Projection):
        def project(self,frame):
            f=held.project(selection.project(frame,self.engine),self.engine)
            return self.remember(replace(f,state=replace(f.state,state_version=f.state.state_version+audit.TAG)))
    def make_session(engine=None):
        e=make_engine() if engine is None else engine
        return Session(base.make_session(e),e)
    @lru_cache
    def interface_signature():
        return version(base.interface_signature(),make_session,audit.TAG,tuple('bonfire_colorless/mixed_hand/'+p for p in SOURCES))
    return SimpleNamespace(make_engine=make_engine,make_session=make_session,interface_signature=interface_signature,checks=audit.for_parent(checks))
edition=wrap(parent,parent.checks)
make_engine,make_session,interface_signature,checks=edition.make_engine,edition.make_session,edition.interface_signature,edition.checks
