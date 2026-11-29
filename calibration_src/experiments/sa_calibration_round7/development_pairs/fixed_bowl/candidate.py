from dataclasses import replace
from functools import lru_cache
from types import SimpleNamespace
from ...bonfire_offerings import Session as Projected
from ...opening_inventory import version
from .session import project

TAG='+bowl-combat-only-potions-v1'
def wrap(parent):
    class Public(Projected):
        def project(self,frame):
            result=project(frame,self.engine)
            return replace(result,state=replace(result.state,state_version=frame.state.state_version+TAG))
    def make_session(engine=None):
        e=parent.make_engine() if engine is None else engine
        return Public(parent.make_session(e),e)
    @lru_cache
    def signature():return version(parent.interface_signature(),make_session,TAG,
                                   ('development_pairs/fixed_bowl/session.py','development_pairs/fixed_bowl/candidate.py'))
    return SimpleNamespace(__name__=parent.__name__+'.fixed_bowl',interface_signature=signature,checks=parent.checks,
                           make_engine=parent.make_engine,make_session=make_session)
