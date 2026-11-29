from dataclasses import replace
from functools import lru_cache
from types import SimpleNamespace
from ...bonfire_offerings import Session as Projected
from ...opening_inventory import version
from . import session,children

TAG='+r7-post-draw-and-horn-split-v1'
def wrap(parent):
    class Public(Projected):
        def project(self,f):return replace(f,state=replace(f.state,state_version=f.state.state_version+TAG))
    def make_session(engine=None):
        e=parent.make_engine() if engine is None else engine
        return Public(children.attach(session.attach(parent.make_session(e))),e)
    @lru_cache
    def signature():
        return version(parent.interface_signature(),make_session,TAG,('development_pairs/following_combat/session.py','development_pairs/following_combat/children.py','development_pairs/following_combat/candidate.py'))
    return SimpleNamespace(__name__=parent.__name__+'.following_combat',make_engine=parent.make_engine,make_session=make_session,
                           interface_signature=signature,checks=parent.checks)
