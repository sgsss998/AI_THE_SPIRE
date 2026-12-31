"""Bind the joined reward, generated-choice and end-of-combat rules before all registered coordinate projections."""
from dataclasses import replace
from functools import lru_cache
from types import SimpleNamespace
from ...bonfire_offerings import Session
from ...opening_inventory import version
from ..discovery_after_casualty import edition as discovery
from ..ectoplasm_elite_claims import candidate as rewards

parent = rewards.wrap(discovery.core)
TAG = '+registered-joint-rewards-casualty-terminal-v1'
SOURCES = ('development_pairs/joint_discovery_replay/core_entry.py','development_pairs/joint_discovery_replay/panache_entry.py',
           'development_pairs/three_key_endgame/terminal.py','deep_state/historical_routes/current/build_paths/panache/count.cpp')

def strip(f):
    if f.state.state_version.count(TAG)!=1:raise ValueError('Unknown combined state registration')
    return replace(f,state=replace(f.state,state_version=f.state.state_version.replace(TAG,'')))
class Public(Session):
    def project(self,f):
        return replace(f,state=replace(f.state,state_version=f.state.state_version+TAG))
make_engine=parent.make_engine
def make_session(engine=None):
    e=make_engine() if engine is None else engine
    return Public(parent.make_session(e),e)
def frame(f):return parent.checks.audit_frame(strip(f))
def transition(b,a,f):return parent.checks.audit_transition(strip(b),a,strip(f))
checks=SimpleNamespace(audit_frame=frame,audit_transition=transition)
@lru_cache
def interface_signature():return version(parent.interface_signature(),make_session,TAG,SOURCES)
