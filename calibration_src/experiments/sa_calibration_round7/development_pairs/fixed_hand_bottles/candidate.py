from dataclasses import replace
from functools import lru_cache
from types import SimpleNamespace
from ...bonfire_offerings import Session as Projected
from ...opening_inventory import version
from .session import HandBottles
TAG='+physical-purity-retain-survivor-belt-v1'
def wrap(parent):
    class Public(HandBottles,Projected):
        def project(self,frame):
            result=super().project(frame)
            result=replace(result,state=replace(result.state,state_version=frame.state.state_version+TAG))
            self.public=result
            return result
    def make_session(engine=None):
        e=parent.make_engine() if engine is None else engine
        return Public(parent.make_session(e),e)
    @lru_cache
    def signature():
        return version(parent.interface_signature(),make_session,TAG,
            tuple('development_pairs/fixed_hand_bottles/'+name for name in ('session.py','queue.cpp','candidate.py')))
    return SimpleNamespace(__name__=parent.__name__+'.fixed_hand_bottles',make_engine=parent.make_engine,
            make_session=make_session,interface_signature=signature,checks=parent.checks)
