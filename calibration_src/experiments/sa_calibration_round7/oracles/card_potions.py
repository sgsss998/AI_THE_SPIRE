"""Compose the physical card-producing potion audit and the inherited S3173 checks."""
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from ..selection_inventory.card_potions import audit
from . import hand_potions

audit_frame=_local_dependencies(hand_potions.audit_frame,audit=audit)
audit_transition=_local_dependencies(hand_potions.audit_transition,audit=audit)
