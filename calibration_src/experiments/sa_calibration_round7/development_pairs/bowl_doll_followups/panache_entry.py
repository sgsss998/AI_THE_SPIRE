"""Apply the signed terminal counter at its declared coordinate, retaining the registered 3446-field layout."""
from dataclasses import replace
from types import SimpleNamespace
from ...bonfire_offerings import Session
from ...deep_state.historical_routes.current.build_paths.panache.wide import compose
from ..three_key_endgame import terminal
from ..joint_discovery_replay import core_entry
from . import map_entry as panache_parent

layout=compose.wrap(panache_parent,panache_parent.interface_signature())
corrected=terminal.wrap(layout)

def label(f,add):
    name=f.state.state_version
    if name.count(core_entry.TAG)!=1 or len(f.state.vector)!=compose.INDEX+1:
        raise ValueError('Terminal counter received an unregistered coordinate or signed rule')
    if add:
        if name.endswith(terminal.TAG):raise ValueError('Terminal rule duplicated')
        name+=terminal.TAG
    else:
        if not name.endswith(terminal.TAG):raise ValueError('Missing terminal rule on the corrected frame')
        name=name.removesuffix(terminal.TAG)
    return replace(f,state=replace(f.state,state_version=name))

class Public(Session):
    def project(self,f):return label(f,False)
make_engine=layout.make_engine
interface_signature=layout.interface_signature
def make_session(engine=None):
    e=make_engine() if engine is None else engine
    return Public(corrected.make_session(e),e)
def frame(f):return corrected.checks.audit_frame(label(f,True))
def transition(b,a,f):return corrected.checks.audit_transition(label(b,True),a,label(f,True))
checks=SimpleNamespace(audit_frame=frame,audit_transition=transition)
