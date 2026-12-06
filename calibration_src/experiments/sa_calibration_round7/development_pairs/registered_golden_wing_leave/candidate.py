"""Compose Golden Wing's actionable result page with an independently signed parent environment."""
from dataclasses import replace
from functools import lru_cache
from types import SimpleNamespace
from ...bonfire_offerings import Session
from ...opening_inventory import version
from ...oracles.step_checks import mismatch
from ..registered_book_and_event_transforms import edition as parent
from . import session

TAG='+golden-wing-result-inventory-v1'
FILES=tuple('development_pairs/registered_golden_wing_leave/'+n for n in ('candidate.py','session.py'))
def wrap(base):
    Public=session.public_class(Session,TAG)
    def make_session(engine=None):
        e=base.make_engine() if engine is None else engine
        return Public(base.make_session(e),e)
    @lru_cache
    def signature():return version(base.interface_signature(),make_session,TAG,FILES)
    def strip(f):
        name=f.state.state_version
        if name.count(TAG)!=1:raise ValueError('Golden Wing interface tag missing')
        return replace(f,state=replace(f.state,state_version=name.replace(TAG,'')))
    def underlying(f):return getattr(f,'wing_parent',None) or f
    def frame(f):
        visible=strip(f);physical=underlying(visible);issues=list(base.checks.audit_frame(physical))
        if visible is not physical:
            expected=session.shown(physical)
            if any(getattr(visible,k)!=getattr(expected,k) for k in ('state','supported_actions','policy_mask','action_gaps','done','page','engine_steps')):
                issues.append(mismatch('wing_result_belt','physical potions, event and Leave button',visible.page))
        return issues
    def transition(b,a,f):
        left,right=strip(b),strip(f);start,end=underlying(left),underlying(right)
        if start.frame_id==end.frame_id and left.page==session.PAGE:
            if a!=110 or right.page==session.PAGE:return [mismatch('wing_result_leave','Leave to physical map',(a,right.page))]
            return frame(f)
        return base.checks.audit_transition(start,a,end)
    return SimpleNamespace(__name__=__name__,__file__=__file__,make_engine=base.make_engine,make_session=make_session,
            interface_signature=signature,checks=SimpleNamespace(audit_frame=frame,audit_transition=transition))
runtime=wrap(parent)
make_engine,make_session=runtime.make_engine,runtime.make_session
interface_signature,checks=runtime.interface_signature,runtime.checks
