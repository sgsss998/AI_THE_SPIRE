from dataclasses import replace
from functools import lru_cache
from types import SimpleNamespace
from ...bonfire_offerings import Session as Projection
from ...opening_inventory import version
from . import session

TAG='+retail-matching-obtain-hooks-v1'
SOURCES=tuple('development_pairs/matching_inventory/'+f for f in ('candidate.py','session.py','BEHAVIOR.json'))
def wrap(parent):
    def make_engine(**kwargs):return session.install(parent.make_engine(**kwargs))
    class Public(Projection):
        def project(self,f):return replace(f,state=replace(f.state,state_version=f.state.state_version+TAG))
    def make_session(engine=None):
        e=make_engine() if engine is None else session.install(engine)
        return Public(parent.make_session(e),e)
    @lru_cache
    def signature():return version(parent.interface_signature(),make_session,TAG,SOURCES)
    return SimpleNamespace(__name__=parent.__name__+'.matching_inventory',__file__=__file__,make_engine=make_engine,
                           make_session=make_session,interface_signature=signature,checks=parent.checks)
