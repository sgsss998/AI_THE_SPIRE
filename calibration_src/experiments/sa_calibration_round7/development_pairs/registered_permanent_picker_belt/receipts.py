"""Keep every shared wait receipt tied to the clock that actually executed it."""
from dataclasses import replace
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_selection_controls import timing as parent
from ..registered_hand_bottle_rules.bark import receipts as landing,souls

def note(before,action,after,index,geometry):
    if action==souls.WAIT and before.grid_clock:return landing.note(before,action,after,index,geometry)
    if action!=souls.WAIT:return parent.note(before,action,after,index,geometry)
    left,right=before.grid_clock_parent,after.grid_clock_parent;shape=geometry.current()
    if (parent.exhaust.read(left.state.vector) is not None and not left.state.state_version.endswith(parent.exhaust.TAG)
            and hasattr(left,'picker_parent') and hasattr(right,'picker_parent')):
        left,right=left.picker_parent,right.picker_parent
    inner=SimpleNamespace(current=lambda:replace(shape,version=left.action_version),smoke_offset=geometry.smoke_offset)
    record=parent.note(left,action,right,index,inner)
    return dict(record,source=landing.fingerprint(before).hex(),after=landing.fingerprint(after).hex())
build=bind(landing.build,note=note)
verify_extra=parent.verify_extra
