"""An already-resolved Corpse Explosion may stay on a dead Cultist's physical record."""
from dataclasses import replace
from functools import lru_cache
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ...deep_state.historical_routes.current.awakened import session as previous
from ...opening_inventory import version
from ...bonfire_offerings import Session
from .collector_purse import edition as parent

TAG='+resolved-cultist-corpse-explosion-v1'
RULE=previous.inspector(previous.NAMES,('CULTIST',),('CORPSE_EXPLOSION',))
install=bind(previous.attach,CHECK=RULE)
make_engine=parent.make_engine

class Public(Session):
    def project(self,frame):
        return replace(frame,state=replace(frame.state,state_version=frame.state.state_version+TAG))

def make_session(engine=None):
    engine=make_engine() if engine is None else engine
    return Public(install(parent.make_session(engine)),engine)

@lru_cache
def interface_signature():
    return version(parent.interface_signature(),make_session,TAG,('development_pairs/natural_act_four/cultist_blast.py',))

def strip(frame):
    value=frame.state.state_version
    if not value.endswith(TAG):raise ValueError('Unexpected resolved-Cultist version')
    return replace(frame,state=replace(frame.state,state_version=value.removesuffix(TAG)))

def audit_frame(frame):return parent.checks.audit_frame(strip(frame))
def audit_transition(before,action,after):return parent.checks.audit_transition(strip(before),action,strip(after))
checks=SimpleNamespace(audit_frame=audit_frame,audit_transition=audit_transition)
