"""Check both the inherited public state and the independent pending effect schema."""
from dataclasses import replace
from . import dome
from ..selection_inventory import audit

def prefix(frame):
    return replace(frame,state=replace(frame.state,vector=frame.state.vector[:3173]))

def audit_frame(frame):
    return dome.audit_frame(prefix(frame))+audit.audit_frame(frame)

def audit_transition(before,action,after):
    return dome.audit_transition(prefix(before),action,prefix(after))+audit.audit_transition(before,action,after)
