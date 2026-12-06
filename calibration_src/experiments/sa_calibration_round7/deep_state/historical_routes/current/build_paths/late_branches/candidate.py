"""Optional Nightmare picker correction on the signed 3446-field model."""
from dataclasses import replace
from functools import lru_cache
from experiments.sa_calibration_round7 import panache_relics_and_encounters as base
from ...awakened.candidate import Projected,version
from . import session

TAG='+awakened-revived-nightmare-hand-v1'
checks=base.checks
def make_engine(**kw):
    return session.install(base.make_engine(**kw))
class Session(Projected):
    def project(self,frame):
        return replace(frame,state=replace(frame.state,state_version=frame.state.state_version+TAG))
def make_session(engine=None):
    e=make_engine() if engine is None else engine
    return Session(session.attach(base.make_session(e)),e)
@lru_cache
def interface_signature():
    prefix='deep_state/historical_routes/current/build_paths/late_branches/'
    return version(base.interface_signature(),make_session,TAG,(prefix+'session.py',prefix+'candidate.py'))
