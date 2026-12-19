from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_three_shapes import core_entry as builder
from ..registered_courier_and_combat_rewards import edition as base
from ..registered_rewards_and_guardian.composition import compose
from . import session,history
from dataclasses import replace,fields
from types import SimpleNamespace
from ...oracles.step_checks import mismatch
FILES=tuple('development_pairs/registered_split_skill_discard/'+n for n in ('candidate.py','session.py','history.py'))+(
    'development_pairs/registered_split_discard/session.py','double_split/session.py')
build=bind(builder.wrap,session=session,TAG='+split-survivor-acrobatics-discard-v1',FILES=FILES)
TAG='+split-survivor-acrobatics-discard-v1'
def underlying(frame):
    return frame.retired_source if isinstance(frame,history.Recorded) else replace(frame,state=replace(frame.state,state_version=frame.state.state_version.removesuffix(TAG)))
def wrap(parent):
    rule=build(parent)
    def audit(frame):
        src=underlying(frame);issues=list(parent.checks.audit_frame(src))
        if frame.state.state_version!=src.state.state_version+TAG:issues.append(mismatch('retired slime version',src.state.state_version+TAG,frame.state.state_version))
        if not isinstance(frame,history.Recorded):return issues
        try:want=history.replay_receipts(src,frame.retired_receipts)
        except ValueError as error:return issues+[mismatch('retired slime body','valid recorded physical actor',str(error))]
        if frame.state.vector!=want:issues.append(mismatch('retired slime fields','only original retired display',frame.page))
        if any(getattr(frame,f.name)!=getattr(src,f.name) for f in fields(history.ModelFrame) if f.name!='state'):
            issues.append(mismatch('retired slime inherited menu','same original actions, masks and resource envelope',frame.page))
        return issues
    rule.checks=SimpleNamespace(audit_frame=audit,audit_transition=lambda before,a,after:parent.checks.audit_transition(underlying(before),a,underlying(after)))
    return rule
runtime,geometry,SilentA20=compose(base,(wrap,))
make_engine,make_session,interface_signature,checks=runtime.make_engine,runtime.make_session,runtime.interface_signature,runtime.checks
