from dataclasses import replace
from functools import lru_cache
from types import SimpleNamespace
from ... import courier_process_sales as base
from ...bonfire_offerings import Session as Projection
from ...opening_inventory import version
from ...event_balances import session as balance
from .session import install
TAG='+goop-augmenter-and-matching-relics-v1'
SOURCES=('deep_events/v70_encounters/candidate.py','deep_events/v70_encounters/session.py','deep_events/v70_encounters/omamori.py')
def wrap(parent):
    def make_engine(**kwargs):return install(parent.make_engine(**kwargs))
    class Public(Projection):
        def project(self,f):
            f=balance.project(f,self.engine)
            return replace(f,state=replace(f.state,state_version=f.state.state_version+TAG))
    def make_session(engine=None):
        e=engine if engine is not None else make_engine()
        return Public(parent.make_session(e),e)
    @lru_cache
    def interface_signature():return version(parent.interface_signature(),make_session,TAG,SOURCES)
    return SimpleNamespace(make_engine=make_engine,make_session=make_session,interface_signature=interface_signature,
                            courier_parent_signature=getattr(parent,'courier_parent_signature',None),courier_extra=getattr(parent,'courier_extra',0),checks=parent.checks)
edition=wrap(base)
make_engine,make_session,interface_signature,checks=edition.make_engine,edition.make_session,edition.interface_signature,edition.checks
courier_parent_signature,courier_extra=edition.courier_parent_signature,edition.courier_extra
