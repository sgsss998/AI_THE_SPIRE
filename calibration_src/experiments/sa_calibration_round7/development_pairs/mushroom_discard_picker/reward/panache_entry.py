from types import SimpleNamespace
from ...casualty_and_endgame import panache_entry as parent
from . import map_entry as panache_parent
layout=parent.compose.wrap(panache_parent,panache_parent.interface_signature())
corrected=parent.terminal.wrap(layout)
installed=parent.dream.wrap(parent.belt.wrap(corrected))
make_engine=installed.make_engine
interface_signature=layout.interface_signature
def make_session(engine=None):
    e=make_engine() if engine is None else engine
    return parent.Public(installed.make_session(e),e)
def frame(f):return corrected.checks.audit_frame(parent.label(f,False))
def transition(b,a,f):return corrected.checks.audit_transition(parent.label(b,False),a,parent.label(f,False))
checks=SimpleNamespace(audit_frame=frame,audit_transition=transition)
