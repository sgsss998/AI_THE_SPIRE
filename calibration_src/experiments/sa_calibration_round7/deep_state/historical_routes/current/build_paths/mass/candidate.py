from dataclasses import replace
from functools import lru_cache
from experiments.sa_calibration_round7 import process_oil_and_splits as base
from experiments.sa_calibration_round7.bonfire_offerings import Session as Projected
from experiments.sa_calibration_round7.opening_inventory import version
from . import session
TAG='+r7-writhing-mass-ordinary-loot-v1'
checks=base.checks
def make_engine(**kwargs):return session.install(base.make_engine(**kwargs))
class Session(Projected):
    def project(self,frame):
        f=session.project(frame,self.engine)
        return replace(f,state=replace(f.state,state_version=f.state.state_version+TAG))
def make_session(engine=None):
    engine=make_engine() if engine is None else engine
    return Session(base.make_session(engine),engine)
@lru_cache
def interface_signature():return version(base.interface_signature(),make_session,TAG,('deep_state/historical_routes/current/build_paths/mass/session.py','deep_state/historical_routes/current/build_paths/mass/candidate.py'))
