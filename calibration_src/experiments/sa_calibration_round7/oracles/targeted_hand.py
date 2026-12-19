"""Read queued monster targets independently of the public action publisher."""
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from . import hand_potions
from ..selection_inventory.targeted_belt import audit

audit_frame=_local_dependencies(hand_potions.audit_frame,audit=audit)
audit_transition=_local_dependencies(hand_potions.audit_transition,audit=audit)
