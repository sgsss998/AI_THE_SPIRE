"""Join the verified semantic repairs before attaching stochastic shop and reversible inventory views."""
from dataclasses import replace
from functools import lru_cache
from .bonfire_offerings import Session as Projected
from .opening_inventory import version
from .development_pairs.reward_cohort.edition import core as previous
from .deep_state.historical_routes.current.build_paths.panache import session as targets

make_engine=previous.make_engine
checks=previous.checks
TAG='+confirmed-panache-surviving-targets-v1'
SOURCES=('verified_relics_and_panache_targets.py','deep_state/historical_routes/current/build_paths/panache/session.py')
class Public(Projected):
    def project(self,f):
        return replace(f,state=replace(f.state,state_version=f.state.state_version+TAG))

def make_session(engine=None):
    e=make_engine() if engine is None else engine
    return Public(targets.attach(previous.make_session(e)),e)

@lru_cache
def interface_signature():
    return version(previous.interface_signature(),make_session,TAG,SOURCES)
