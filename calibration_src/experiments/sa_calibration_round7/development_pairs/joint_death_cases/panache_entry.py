"""Apply floor-51 terminal, floor-50 belt and first-form Nightmare in this order without shifting any coordinates."""
from dataclasses import replace
from types import SimpleNamespace
from ...bonfire_offerings import Session
from ...deep_state.historical_routes.current.build_paths.panache.wide import compose
from ..three_key_endgame import terminal,belt,dream
from ..casualty_and_endgame import core_entry
from . import map_entry as panache_parent

layout=compose.wrap(panache_parent,panache_parent.interface_signature())
corrected=terminal.wrap(layout)
installed=dream.wrap(belt.wrap(corrected))
sequence=terminal.TAG+belt.TAG+dream.TAG
make_engine=installed.make_engine
interface_signature=layout.interface_signature

def label(f,strip):
    name=f.state.state_version
    if len(f.state.vector)!=compose.INDEX+1 or name.count(core_entry.TAG)!=1:
        raise ValueError('Unexpected Panache geometry or unsigned late rules')
    if strip:
        if not name.endswith(sequence) or any(name.count(tag)!=1 for tag in (terminal.TAG,belt.TAG,dream.TAG)):
            raise ValueError('Endgame rules out of order')
        name=name.removesuffix(sequence)
    else:
        if any(tag in name for tag in (terminal.TAG,belt.TAG,dream.TAG)):raise ValueError('Late rules activated twice')
        name+=terminal.TAG
    return replace(f,state=replace(f.state,state_version=name))

class Public(Session):
    def project(self,f):return label(f,True)

def make_session(engine=None):
    e=make_engine() if engine is None else engine
    return Public(installed.make_session(e),e)

def frame(f):return corrected.checks.audit_frame(label(f,False))
def transition(b,a,f):return corrected.checks.audit_transition(label(b,False),a,label(f,False))
checks=SimpleNamespace(audit_frame=frame,audit_transition=transition)
