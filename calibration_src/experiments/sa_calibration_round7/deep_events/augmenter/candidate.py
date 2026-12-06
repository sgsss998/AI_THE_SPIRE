from dataclasses import replace
from functools import lru_cache
from types import SimpleNamespace
from ... import split_ending
from ...bonfire_offerings import Session as Projection
from ...opening_inventory import version
from .session import install
TAG='+augmenter-two-physical-cards-v1'
SOURCES=tuple('deep_events/augmenter/'+n for n in ('candidate.py','session.py','POOLS.json'))
def wrap(parent):
    def make_engine(*,neow_curse_timing='settled'):return install(parent.make_engine(neow_curse_timing=neow_curse_timing))
    class Session(Projection):
        def project(self,f):return replace(f,state=replace(f.state,state_version=f.state.state_version+TAG))
    def make_session(engine=None):
        e=engine if engine is not None else make_engine()
        return Session(parent.make_session(e),e)
    @lru_cache
    def interface_signature():return version(parent.interface_signature(),make_session,TAG,SOURCES)
    from ...oracles import living_relics
    return SimpleNamespace(make_engine=make_engine,make_session=make_session,interface_signature=interface_signature,checks=getattr(parent,'checks',living_relics))
edition=wrap(split_ending)
make_engine,make_session,interface_signature,checks=edition.make_engine,edition.make_session,edition.interface_signature,edition.checks
