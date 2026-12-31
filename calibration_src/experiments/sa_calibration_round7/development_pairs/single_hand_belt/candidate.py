from dataclasses import replace
from functools import lru_cache
from types import SimpleNamespace
from ...opening_inventory import version
from ...bonfire_offerings import Session as Projected
from . import session,audit
TAG='+single-hand-nightmare-forethought-belt-v1'
SOURCES=('development_pairs/single_hand_belt/session.py','development_pairs/single_hand_belt/candidate.py','development_pairs/single_hand_belt/audit.py',
         'selection_inventory/queued_drinks/session.py','selection_inventory/queued_drinks/effects.cpp',
         'selection_inventory/remaining_belt/session.py','selection_inventory/remaining_belt/effects.cpp')
def trimmed(frame):
    name=frame.state.state_version
    if not name.endswith(TAG):raise ValueError('Unregistered hand-belt state')
    return replace(frame,state=replace(frame.state,state_version=name.removesuffix(TAG)))

def wrap(parent):
    def make_engine(**kwargs):return session.install(parent.make_engine(**kwargs))
    class Public(Projected):
        def project(self,f):return replace(f,state=replace(f.state,state_version=f.state.state_version+TAG))
    def make_session(engine=None):
        e=make_engine() if engine is None else engine
        if not getattr(e,'_physical_single_hand_belt',False):session.install(e)
        return Public(parent.make_session(e),e)
    @lru_cache
    def signature():return version(parent.interface_signature(),make_session,TAG,SOURCES)
    return SimpleNamespace(__name__=parent.__name__+'.single_hand_belt',__file__=__file__,make_engine=make_engine,
        make_session=make_session,interface_signature=signature,checks=SimpleNamespace(audit_frame=lambda f:parent.checks.audit_frame(trimmed(f)),audit_transition=lambda b,a,f:[*parent.checks.audit_transition(trimmed(b),a,trimmed(f)),*audit.transition(b,a,f)]))
