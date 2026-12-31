from dataclasses import replace
from functools import lru_cache
from ..fairy.retain import candidate as base
from experiments.sa_calibration_round7.bonfire_offerings import Session as Projected
from experiments.sa_calibration_round7.opening_inventory import version
from . import session

TAG='+r7-third-act-physical-bonfire-v1'
checks=base.checks
def make_engine(**kwargs):return session.install(base.make_engine(**kwargs))
class Session(Projected):
    def project(self,f):return replace(f,state=replace(f.state,state_version=f.state.state_version+TAG))
def make_session(engine=None):
    e=make_engine() if engine is None else engine
    return Session(base.make_session(e),e)
@lru_cache
def interface_signature():return version(base.interface_signature(),make_session,TAG,('deep_state/historical_routes/current/build_paths/bonfire/session.py','deep_state/historical_routes/current/build_paths/bonfire/candidate.py'))
