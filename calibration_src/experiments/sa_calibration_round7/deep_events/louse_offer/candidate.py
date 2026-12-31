from dataclasses import replace
from functools import lru_cache
from types import SimpleNamespace
from ... import physical_cards_and_bronze as base
from ...bonfire_offerings import Session as Projection
from ...opening_inventory import version
from ...oracles import living_relics
from . import session
TAG='+louse-queued-power-v1'
SOURCES=('deep_events/louse_offer/candidate.py','deep_events/louse_offer/session.py')
def wrap(parent):
    class Public(Projection):
        def project(self,f):return replace(f,state=replace(f.state,state_version=f.state.state_version+TAG))
    def make_session(engine=None):
        e=engine if engine is not None else parent.make_engine()
        return Public(session.attach(parent.make_session(e),e),e)
    @lru_cache
    def interface_signature():return version(parent.interface_signature(),make_session,TAG,SOURCES)
    return SimpleNamespace(make_engine=parent.make_engine,make_session=make_session,interface_signature=interface_signature,checks=getattr(parent,'checks',living_relics))
edition=wrap(base)
make_engine,make_session,interface_signature,checks=edition.make_engine,edition.make_session,edition.interface_signature,edition.checks
