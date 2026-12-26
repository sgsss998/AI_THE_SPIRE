"""Stable action IDs for up to 64 displayed choices. Slot numbers here are zero-based."""
from numbers import Integral

from . import policy_actions as previous

POLICY_VERSION = "silent-canonical-row-a193-v1"
NATIVE_VERSION = "communicationmod-193-v1"
ACTION_COUNT = 193
CHOICE_COUNT = 64
FIRST_CHOICE = 110
OLD_CHOICE_COUNT = 60
FIRST_EXTRA = previous.A189_SIZE


def _index(value, limit, name):
    if isinstance(value, bool) or not isinstance(value, Integral) or not 0 <= value < limit:
        raise ValueError(f"{name} must be an integer from 0 through {limit-1}")
    return int(value)


def choice_action(slot):
    slot = _index(slot, CHOICE_COUNT, "Displayed choice slot")
    if slot < OLD_CHOICE_COUNT:
        return FIRST_CHOICE + slot
    return FIRST_EXTRA + slot - OLD_CHOICE_COUNT


def choice_slot(action_id):
    action_id = _index(action_id, ACTION_COUNT, "Action ID")
    if FIRST_CHOICE <= action_id < FIRST_CHOICE + OLD_CHOICE_COUNT:
        return action_id - FIRST_CHOICE
    if action_id >= FIRST_EXTRA:
        return OLD_CHOICE_COUNT + action_id - FIRST_EXTRA
    return None


def policy_to_native(action_id, binding, *, frame_id, source_version):
    """Translate coordinates only. The live native executor still validates visible choices."""
    if source_version != POLICY_VERSION:
        raise previous.TargetBindingError("Expected the 193-action policy contract")
    action_id = _index(action_id, ACTION_COUNT, "Policy action")
    if action_id >= FIRST_EXTRA:
        if not isinstance(binding, previous.TargetBinding):
            raise previous.TargetBindingError("Expected a current paired-frame binding")
        binding.check_frame(frame_id)
        return action_id
    return previous.policy_to_native(action_id, binding, frame_id=frame_id,
                                     source_version=previous.POLICY_VERSION)


def native_to_policy(action_id, binding, *, frame_id, source_version):
    if source_version != NATIVE_VERSION:
        raise previous.TargetBindingError("Expected the 193-action native contract")
    action_id = _index(action_id, ACTION_COUNT, "Native action")
    if action_id >= FIRST_EXTRA:
        if not isinstance(binding, previous.TargetBinding):
            raise previous.TargetBindingError("Expected a current paired-frame binding")
        binding.check_frame(frame_id)
        return action_id
    return previous.native_to_policy(action_id, binding, frame_id=frame_id,
                                     source_version=previous.NATIVE_VERSION)


def _mask(values):
    if not isinstance(values,(list,tuple)) or len(values) != ACTION_COUNT:
        raise previous.TargetBindingError("Expected all 193 action positions")
    if any(not isinstance(v,Integral) or v not in (0,1) for v in values):
        raise previous.TargetBindingError("Action mask must contain booleans or integer bits")
    return tuple(map(bool,values))


def policy_mask_to_native(mask, binding, *, frame_id, source_version):
    if source_version != POLICY_VERSION:
        raise previous.TargetBindingError("Expected a canonical 193-action mask")
    bits = _mask(mask)
    low = previous.policy_mask_to_native(bits[:FIRST_EXTRA], binding, frame_id=frame_id,
                                         source_version=previous.POLICY_VERSION)
    return low + bits[FIRST_EXTRA:]


def native_mask_to_policy(mask, binding, *, frame_id, source_version):
    if source_version != NATIVE_VERSION:
        raise previous.TargetBindingError("Expected a native 193-action mask")
    bits = _mask(mask)
    low = previous.native_mask_to_policy(bits[:FIRST_EXTRA], binding, frame_id=frame_id,
                                         source_version=previous.NATIVE_VERSION)
    return low + bits[FIRST_EXTRA:]
