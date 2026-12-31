from dataclasses import replace
from functools import lru_cache
from types import SimpleNamespace
from ...bonfire_offerings import Session
from ...opening_inventory import version
from ..registered_courier_and_combat_rewards import edition as parent
from ...oracles.step_checks import mismatch
from . import session

TAG='+wheel-original-injury-timing-v1'
FILES=tuple('development_pairs/registered_wheel_damage_timing/'+n for n in ('candidate.py','session.py'))
def wrap(base):
    Public=session.public_class(Session,TAG)
    def make_session(engine=None):
        e=base.make_engine() if engine is None else engine
        return Public(base.make_session(e),e)
    @lru_cache
    def signature():return version(base.interface_signature(),make_session,TAG,FILES)
    def strip(f):
        n=f.state.state_version
        if n.count(TAG)!=1:raise ValueError('Wheel interface tag missing')
        return replace(f,state=replace(f.state,state_version=n.replace(TAG,'')))
    def underlying(f):
        return getattr(f,'wheel_parent',None) or f
    def frame(f):
        visible=strip(f);raw=underlying(visible);issues=list(base.checks.audit_frame(raw))
        if raw is not visible:
            expected=session.shown(raw,visible.wheel_offer,visible.wheel_stage)
            if any(getattr(visible,k)!=getattr(expected,k) for k in ('state','supported_actions','policy_mask','action_gaps','done','page','engine_steps')):
                issues.append(mismatch('wheel_injury_menu','signed phase, exact potion actions, HP and quote',visible.page))
        return issues
    def transition(b,a,f):
        left,right=strip(b),strip(f);source,target=underlying(left),underlying(right)
        if source.frame_id==target.frame_id and getattr(left,'wheel_stage',-1) in (0,3):
            stages=(left.wheel_stage,getattr(right,'wheel_stage',-1))
            if a!=110 or stages not in ((0,1),(3,-1)):
                return [mismatch('wheel_injury_virtual_choice','play to spin or leave to map',(stages,a))]
            return frame(f)
        return base.checks.audit_transition(source,a,target)
    return SimpleNamespace(__name__=__name__,__file__=__file__,make_engine=base.make_engine,make_session=make_session,
               interface_signature=signature,checks=SimpleNamespace(audit_frame=frame,audit_transition=transition))
runtime=wrap(parent)
make_engine,make_session=runtime.make_engine,runtime.make_session
interface_signature,checks=runtime.interface_signature,runtime.checks
