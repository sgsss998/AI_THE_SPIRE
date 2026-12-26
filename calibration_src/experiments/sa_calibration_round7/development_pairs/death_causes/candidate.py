from dataclasses import replace
from functools import lru_cache
from types import SimpleNamespace
from ...bonfire_offerings import Session as Projected
from ...opening_inventory import version
from . import blast
TAG='+physical-corpse-explosion-v1'
def wrap(parent):
    class Public(Projected):
        def project(self,f):return replace(f,state=replace(f.state,state_version=f.state.state_version+TAG))
    def make_session(engine=None):
        e=parent.make_engine() if engine is None else engine
        return Public(blast.attach(parent.make_session(e)),e)
    @lru_cache
    def signature():
        return version(parent.interface_signature(),make_session,TAG,('development_pairs/death_causes/counter.cpp','development_pairs/death_causes/blast.py','development_pairs/death_causes/candidate.py'))
    return SimpleNamespace(__name__=parent.__name__+'.blast',make_engine=parent.make_engine,make_session=make_session,
                           interface_signature=signature,checks=parent.checks)
