"""Reuse the signed terminal-counter rule at its registered coordinate."""
from types import SimpleNamespace
from ..joint_discovery_replay import panache_entry as original
from . import map_entry as panache_parent

layout=original.compose.wrap(panache_parent,panache_parent.interface_signature())
corrected=original.terminal.wrap(layout)
make_engine=layout.make_engine
interface_signature=layout.interface_signature
def make_session(engine=None):
    e=make_engine() if engine is None else engine
    return original.Public(corrected.make_session(e),e)
def frame(f):return corrected.checks.audit_frame(original.label(f,True))
def transition(b,a,f):return corrected.checks.audit_transition(original.label(b,True),a,original.label(f,True))
checks=SimpleNamespace(audit_frame=frame,audit_transition=transition)
