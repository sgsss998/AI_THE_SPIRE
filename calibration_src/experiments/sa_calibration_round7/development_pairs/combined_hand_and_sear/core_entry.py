"""Select the terminal boss and hand bottles at the 3430-field stage of the registered layout."""
from dataclasses import replace
from functools import lru_cache
from types import SimpleNamespace
from ...bonfire_offerings import Session as Projected
from ...opening_inventory import version
from ..hexaghost_terminal import core_entry as parent
from ..fixed_hand_bottles import candidate as hand_potions
from ..single_hand_belt import candidate as one_hand,audit as hand_audit
middle=hand_potions.wrap(parent)
edition=one_hand.wrap(middle)
TAG='+verified-joint-hand-checks-v1'
make_engine=edition.make_engine

class Public(Projected):
    def project(self,f):return replace(f,state=replace(f.state,state_version=f.state.state_version+TAG))

def make_session(engine=None):
    e=engine if engine is not None else make_engine()
    return Public(edition.make_session(e),e)

def base_frame(f):
    # Map-return removes its six fields but retains old reward labels after this core's version.
    # Remove only these two signed labels and keep all inherited projection metadata.
    text=f.state.state_version;own=one_hand.TAG+TAG
    if len(f.state.vector)!=3430 or len(f.supported_actions)!=224 or text.count(own)!=1:
        raise ValueError('Unregistered physical hand-belt decision frame')
    return replace(f,state=replace(f.state,state_version=text.replace(own,'')))

def audit_frame(f):return middle.checks.audit_frame(base_frame(f))
def audit_transition(b,a,f):
    return [*middle.checks.audit_transition(base_frame(b),a,base_frame(f)),*hand_audit.transition(b,a,f)]
checks=SimpleNamespace(audit_frame=audit_frame,audit_transition=audit_transition)

@lru_cache
def interface_signature():
    return version(edition.interface_signature(),make_session,TAG,('development_pairs/combined_hand_and_sear/core_entry.py',))
