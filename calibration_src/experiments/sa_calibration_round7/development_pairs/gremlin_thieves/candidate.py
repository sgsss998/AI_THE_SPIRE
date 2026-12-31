from dataclasses import replace
from functools import lru_cache
from types import SimpleNamespace
from ...bonfire_offerings import Session as Projection
from ...opening_inventory import version
from . import session

TAG='+r7-settled-gremlin-and-thief-casualties-v1'
def wrap(parent):
    class Public(Projection):
        def project(self,f):return replace(f,state=replace(f.state,state_version=f.state.state_version+TAG))
    def make_session(engine=None):
        e=parent.make_engine() if engine is None else engine
        return Public(session.attach(parent.make_session(e)),e)
    @lru_cache
    def interface_signature():
        return version(parent.interface_signature(),make_session,TAG,tuple('development_pairs/gremlin_thieves/'+name for name in ('rules.py','session.py','candidate.py')))
    return SimpleNamespace(__name__=parent.__name__+'.gremlin_thieves',make_engine=parent.make_engine,make_session=make_session,
                           interface_signature=interface_signature,checks=parent.checks)
