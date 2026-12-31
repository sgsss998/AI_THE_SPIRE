"""Versioned opt-in settlement before or after the independent observation supplements."""
from dataclasses import replace
from functools import lru_cache
from types import SimpleNamespace
from silent_env.runtime import StaleFrameError
from ...bonfire_offerings import Session as Projected
from ...opening_inventory import version
from . import session
TAG='+empty-escape-serpent-fruit-v1'
SOURCES=tuple('development_pairs/escape_serpent_fruit/'+name for name in ('session.py','candidate.py'))

def wrap(parent):
    class Public(Projected):
        def project(self,frame):
            f=session.project(self.engine,frame)
            self.latest=replace(f,state=replace(f.state,state_version=f.state.state_version+TAG))
            return self.latest
        def real_action_mask(self,*,frame_id):
            with self._lock:
                if not hasattr(self,"latest") or self.latest.frame_id!=frame_id:raise StaleFrameError("Expired fruit menu")
                return self.latest.policy_mask
    def make_session(engine=None):
        e=engine if engine is not None else parent.make_engine()
        return Public(session.attach(e,parent.make_session(e)),e)
    @lru_cache
    def signature():return version(parent.interface_signature(),make_session,TAG,SOURCES)
    return SimpleNamespace(__name__=parent.__name__+'.escape_serpent_fruit',__file__=__file__,make_engine=parent.make_engine,
                           make_session=make_session,interface_signature=signature,checks=parent.checks)
