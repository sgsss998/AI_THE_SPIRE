from dataclasses import replace
from functools import lru_cache
from types import SimpleNamespace
from ...bonfire_offerings import Session as Parent
from ...opening_inventory import version
from . import session

TAG='+verified-bottled-permanent-removal-v1'
SOURCES=tuple('development_pairs/bottled_removal/'+f for f in ('candidate.py','session.py','removal.cpp'))+(
    'late_shops/remaining_goods/session.py','death_family/thief_rewards/observation/build.py')
def wrap(parent):
    def make_engine(**opts):return session.install(parent.make_engine(**opts))
    class Public(Parent):
        def project(self,f):return replace(f,state=replace(f.state,state_version=f.state.state_version+TAG))
    def make_session(engine=None):
        e=make_engine() if engine is None else session.install(engine)
        return Public(parent.make_session(e),e)
    @lru_cache
    def signature():return version(parent.interface_signature(),make_session,TAG,SOURCES)
    return SimpleNamespace(__name__=parent.__name__+'.bottled_removal',__file__=__file__,make_engine=make_engine,make_session=make_session,
                           interface_signature=signature,checks=parent.checks)
