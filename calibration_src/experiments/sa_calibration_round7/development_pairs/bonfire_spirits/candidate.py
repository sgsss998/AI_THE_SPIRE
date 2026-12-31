from dataclasses import replace
from functools import lru_cache
from types import SimpleNamespace
from ...bonfire_offerings import Session as PublicSession
from ...opening_inventory import version
from . import session

TAG='+bonfire-physical-offerings-v1'
def wrap(parent):
    def make_engine(**options):
        return session.install(parent.make_engine(**options))
    class Public(PublicSession):
        def project(self,frame):
            return replace(frame,state=replace(frame.state,state_version=frame.state.state_version+TAG))
    def make_session(engine=None):
        e=make_engine() if engine is None else engine
        return Public(parent.make_session(e),e)
    @lru_cache
    def signature():
        return version(parent.interface_signature(),make_session,TAG,('development_pairs/bonfire_spirits/session.py','development_pairs/bonfire_spirits/candidate.py','development_pairs/discovery_boundaries/smith.py'))
    return SimpleNamespace(__name__=parent.__name__+'.bonfire_offerings',make_engine=make_engine,
                           make_session=make_session,interface_signature=signature,checks=parent.checks)
