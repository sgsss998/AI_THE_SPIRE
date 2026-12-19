from dataclasses import replace
from functools import lru_cache
from types import SimpleNamespace
from ... import timed_encounters as parent
from ...bonfire_offerings import Session as Projected
from ...opening_inventory import version
from . import session
TAG='+physical-hand-after-casualties-v1'

def wrap(base):
    class Session(Projected):
        def project(self,frame):
            return replace(frame,state=replace(frame.state,state_version=frame.state.state_version+TAG))
    def make_session(engine=None):
        e=base.make_engine() if engine is None else engine
        return Session(session.attach(base.make_session(e)),e)
    @lru_cache
    def interface_signature():
        return version(base.interface_signature(),make_session,TAG,('deep_state/hand_casualties/candidate.py','deep_state/hand_casualties/session.py'))
    return SimpleNamespace(make_engine=base.make_engine,make_session=make_session,interface_signature=interface_signature,checks=base.checks)
runtime=wrap(parent)
make_engine,make_session=runtime.make_engine,runtime.make_session
interface_signature,checks=runtime.interface_signature,runtime.checks
