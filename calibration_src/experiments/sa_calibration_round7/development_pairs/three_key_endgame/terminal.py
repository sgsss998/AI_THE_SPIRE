"""Keep the actual remaining Panache counter in the final combat frame."""
from dataclasses import replace
from functools import lru_cache
from types import SimpleNamespace
from ...bonfire_offerings import Session as Projected
from ...opening_inventory import version
from ...deep_state.historical_routes.current.build_paths.panache import counter
from ...deep_state.historical_routes.current.build_paths.panache.wide import compose as wide

TAG='+panache-at-death-v1'
def terminal(f):
    return f.done and f.state.vector[7] and f.state.vector[974] and f.state.vector[0]==0
def old_frame(f):
    state=f.state
    if not state.state_version.endswith(TAG):raise ValueError('Unregistered terminal Panache frame')
    v=list(state.vector)
    if terminal(f):v[wide.INDEX]=0
    return replace(f,state=replace(state,state_version=state.state_version.removesuffix(TAG),vector=tuple(v)))
def checked(f):
    return [dict(kind='terminal_panache_countdown',at=wide.INDEX)] if terminal(f) and f.state.vector[wide.INDEX] not in (1,2,3,4,5) else []
def wrap(parent):
    class Public(Projected):
        def project(self,f):
            v=list(f.state.vector)
            if terminal(f):
                n=counter.observer().read(self.engine._source._env,f.engine_steps)
                if n not in (1,2,3,4,5):raise ValueError('Final physical Panache counter is missing')
                v[wide.INDEX]=n
            return replace(f,state=replace(f.state,state_version=f.state.state_version+TAG,vector=tuple(v)))
    def make_session(e=None):
        e=parent.make_engine() if e is None else e
        return Public(parent.make_session(e),e)
    @lru_cache
    def signature():
        return version(parent.interface_signature(),make_session,TAG,('development_pairs/three_key_endgame/terminal.py','deep_state/historical_routes/current/build_paths/panache/count.cpp'))
    def audit(f):return [*parent.checks.audit_frame(old_frame(f)),*checked(f)]
    def transition(b,a,f):return [*parent.checks.audit_transition(old_frame(b),a,old_frame(f)),*checked(f)]
    return SimpleNamespace(__name__=parent.__name__+'.terminal_panache',make_engine=parent.make_engine,make_session=make_session,
            interface_signature=signature,checks=SimpleNamespace(audit_frame=audit,audit_transition=transition))
