"""Versioned A189 coordinate conversion, never a legality or capture oracle.

Policy targets name the five monster rows in the existing 1761 observation.
CM targets name its original monster-list positions, including dead entries.
Only the native boundary translates between them. Shape 189 alone cannot tell
these contracts apart; every conversion requires its explicit source version.

TargetBinding checks caller-supplied, frame-local evidence for consistency.
It does not independently prove that two captures describe the same instant.
No monster IDs are accepted as identity evidence or sorted to infer a mapping.
"""
from dataclasses import dataclass
from numbers import Integral
from typing import Tuple

A189_SIZE = 189
POLICY_VERSION = "silent-canonical-row-a189-v1"
NATIVE_VERSION = "communicationmod-189-v3"
BINDING_VERSION = "native-canonical-target-binding-v1"
CANONICAL_ROWS = 5
NATIVE_SLOT_CAPACITY = 6  # interface capacity, not a proved native-game maximum


class TargetBindingError(ValueError):
    pass


def _integer(value, name, low, high):
    if isinstance(value, bool) or not isinstance(value, Integral) or not low <= value <= high:
        raise TargetBindingError(f"{name} must be an integer in {low}..{high}")
    return int(value)


def _bools(values, name, size):
    if not isinstance(values, (tuple, list)) or len(values) != size:
        raise TargetBindingError(f"{name} must have exactly {size} slots")
    if any(type(v) is not bool for v in values):
        raise TargetBindingError(f"{name} requires explicit booleans")
    return tuple(values)


@dataclass(frozen=True)
class TargetBinding:
    """One caller-verified paired frame, retaining original CM dead positions.

    frame IDs are a shared paired-frame key, not native/sim session names.
    order_frame_id and native_frame_id must each identify that same pairing.
    native_to_row is the actual simulator battle.order: -1 means an old list
    entry has no current storage row. Every present row (dead or alive) must
    occur once. Empty storage rows do not occur. Targetable flags must agree.
    Caller must obtain the order and native targetability from pinned captures;
    filling these members with guessed IDs does not establish native fidelity.
    """
    frame_id: str
    order_frame_id: str
    native_frame_id: str
    native_list_size: int
    native_to_row: Tuple[int, ...]
    row_present: Tuple[bool, ...]
    row_targetable: Tuple[bool, ...]
    native_targetable: Tuple[bool, ...]
    version: str = BINDING_VERSION

    def __post_init__(self):
        if self.version != BINDING_VERSION:
            raise TargetBindingError("unsupported target-binding version")
        if type(self.frame_id) is not str or not self.frame_id.strip():
            raise TargetBindingError("a nonempty paired frame_id is required")
        if self.order_frame_id != self.frame_id or self.native_frame_id != self.frame_id:
            raise TargetBindingError("order/native evidence is not bound to the same paired frame")
        if not isinstance(self.native_to_row, (tuple, list)):
            raise TargetBindingError("native_to_row must preserve the complete original list")
        if len(self.native_to_row) > NATIVE_SLOT_CAPACITY:
            raise TargetBindingError("native original list exceeds CM A189 capacity; no truncation")
        _integer(self.native_list_size, "native original list size", 0, NATIVE_SLOT_CAPACITY)
        if len(self.native_to_row) != self.native_list_size:
            raise TargetBindingError("order does not cover the independently supplied native list size")
        order = tuple(_integer(x, "order row", -1, CANONICAL_ROWS - 1) for x in self.native_to_row)
        present = _bools(self.row_present, "row_present", CANONICAL_ROWS)
        rows = _bools(self.row_targetable, "row_targetable", CANONICAL_ROWS)
        native = _bools(self.native_targetable, "native_targetable", len(order))
        refs = tuple(x for x in order if x >= 0)
        if len(refs) != len(set(refs)):
            raise TargetBindingError("multiple original positions name the same canonical row")
        if set(refs) != {i for i, value in enumerate(present) if value}:
            raise TargetBindingError("mapping is incomplete or refers to an absent canonical row")
        if any(target and not exists for target, exists in zip(rows, present)):
            raise TargetBindingError("an absent canonical row cannot be targetable")
        for slot, row in enumerate(order):
            if native[slot] != (rows[row] if row >= 0 else False):
                raise TargetBindingError("native/sim targetability conflicts with the explicit order")
        for name, value in (("native_to_row", order), ("row_present", present),
                            ("row_targetable", rows), ("native_targetable", native)):
            object.__setattr__(self, name, value)

    def check_frame(self, frame_id):
        if type(frame_id) is not str or frame_id != self.frame_id:
            raise TargetBindingError("stale or different paired frame")


def _check(action_id, binding, frame_id, source_version, expected_version):
    if source_version != expected_version:
        raise TargetBindingError("action coordinate version mismatch; explicit historical migration required")
    if not isinstance(binding, TargetBinding):
        raise TargetBindingError("an explicit TargetBinding is required")
    binding.check_frame(frame_id)
    action_id = _integer(action_id, "A189 action", 0, A189_SIZE - 1)
    if action_id in (174, 175):
        raise TargetBindingError("reserved key/click entries are not policy actions")
    return action_id


def _target(action_id):
    if 10 <= action_id < 70:
        encoded, hand = divmod(action_id, 10)
        return "card", hand, encoded - 1
    if 75 <= action_id < 105:
        target, potion = divmod(action_id - 75, 5)
        return "potion", potion, target
    return None


def _encode(kind, slot, target):
    return slot + 10 * (target + 1) if kind == "card" else 75 + slot + 5 * target


def policy_to_native(action_id, binding, *, frame_id, source_version):
    """Coordinate-only conversion; caller still needs a valid native mask."""
    action_id = _check(action_id, binding, frame_id, source_version, POLICY_VERSION)
    target = _target(action_id)
    if target is None:
        return action_id
    kind, slot, row = target
    if row >= CANONICAL_ROWS:
        raise TargetBindingError("policy sixth target block is reserved; S has five monster rows")
    if not binding.row_targetable[row]:
        raise TargetBindingError("policy target is absent, dead, or untargetable")
    original = binding.native_to_row.index(row)
    return _encode(kind, slot, original)


def native_to_policy(action_id, binding, *, frame_id, source_version):
    """Historical/native action migration requires its own paired-frame map."""
    action_id = _check(action_id, binding, frame_id, source_version, NATIVE_VERSION)
    target = _target(action_id)
    if target is None:
        return action_id
    kind, slot, original = target
    if original >= len(binding.native_to_row) or not binding.native_targetable[original]:
        raise TargetBindingError("native target is outside the list, dead, or untargetable")
    return _encode(kind, slot, binding.native_to_row[original])


def _mask(mask):
    if not isinstance(mask, (tuple, list)) or len(mask) != A189_SIZE:
        raise TargetBindingError("mask must retain exactly 189 entries")
    if any(not isinstance(v, Integral) or v not in (0, 1) for v in mask):
        raise TargetBindingError("mask requires boolean or integer 0/1 entries")
    return tuple(bool(v) for v in mask)


def _project(mask, binding, frame_id, source_version, expected_version, convert):
    # Also validate metadata for an all-false mask, rather than accepting it early.
    _check(0, binding, frame_id, source_version, expected_version)
    result = [False] * A189_SIZE
    for action_id, legal in enumerate(_mask(mask)):
        if legal:
            mapped = convert(action_id, binding, frame_id=frame_id, source_version=source_version)
            if result[mapped]:
                raise TargetBindingError("legal mask entries collide after target conversion")
            result[mapped] = True
    return tuple(result)


def native_mask_to_policy(mask, binding, *, frame_id, source_version):
    """Preserve every supplied legal bit; never silently discard an unknown one."""
    return _project(mask, binding, frame_id, source_version, NATIVE_VERSION, native_to_policy)


def policy_mask_to_native(mask, binding, *, frame_id, source_version):
    return _project(mask, binding, frame_id, source_version, POLICY_VERSION, policy_to_native)


def validate_mask_pair(policy_mask, native_mask, binding, *, frame_id,
                       policy_version, native_version):
    """Compare two independently supplied masks after exact coordinate conversion.

    This tests their agreement only, not either mask's independent correctness.
    """
    policy = _mask(policy_mask)
    native = _mask(native_mask)
    projected = native_mask_to_policy(native, binding, frame_id=frame_id, source_version=native_version)
    reverse = policy_mask_to_native(policy, binding, frame_id=frame_id, source_version=policy_version)
    if projected != policy or reverse != native:
        differing = [i for i, (a, b) in enumerate(zip(policy, projected)) if a != b]
        raise TargetBindingError(f"independent masks disagree at policy entries {differing}")
    return True
