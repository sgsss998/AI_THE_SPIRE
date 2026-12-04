"""Audit resolved hand objects and the four explicit relic flags."""
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from ..selection_inventory.residual_potions import audit
from ..relic_switches.session import RELICS
from . import hand_potions
from .step_checks import mismatch

base = _local_dependencies(hand_potions.audit_frame, audit=audit)
audit_transition = _local_dependencies(hand_potions.audit_transition, audit=audit)


def audit_frame(frame):
    issues = base(frame)
    v = frame.state.vector
    if v[2770] != 2:
        return issues
    for i, relic in enumerate(RELICS):
        value = v[2771+i]
        if value not in (0,1) or value and (relic not in v[32:112:2] or i>=2 and not v[7]):
            issues.append(mismatch("invalid_relic_flag_"+str(i), "compatible with held relic and current battle", value))
    return issues
