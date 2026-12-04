"""Same-frame fixed and dynamic simulator action audit in S monster-row coordinates.

This is a simulator boundary, not a native CM boundary. Its targeted A189
actions name observation rows directly. A physical game-list mapping is neither
required nor guessed; native dispatch would require a separately bound map.
"""
from dataclasses import dataclass, fields
import json
from numbers import Integral
from pathlib import Path

from .actions import IllegalGameAction
from .canonical_choices import ActionBinding, dynamic_bindings
from .interface import InterfaceMismatch, InterfaceSignature
from .policy_actions import POLICY_VERSION, CANONICAL_ROWS
from .runtime import (AuditFrame, AuditSession, StaleFrameError,
                      UnverifiedSemanticsError, _serialized)
from .supplement_producer import SupplementError


@dataclass(frozen=True)
class CanonicalAuditFrame(AuditFrame):
    action_version: str = POLICY_VERSION
    action_coordinates: str = "observation_monster_row"
    backend_mask_coordinates: str = "sim_a146"
    audited_scope: str = "simulator_logical_decisions"
    action_bindings: tuple[ActionBinding, ...] = ()
    action_gaps: tuple[str, ...] = ()
    policy_mask: tuple[bool, ...] | None = None
    full_policy_mask_available: bool = False
    training_eligible: bool = False


@dataclass(frozen=True)
class CanonicalFixedContext:
    """Read-only description, never an input accepted for dispatch."""
    frame_id: str
    hand_requires_target: tuple[bool, ...]
    potion_requires_target: tuple[bool | None, ...]
    row_present: tuple[bool, ...]
    row_targetable: tuple[bool, ...]
    backend_mask: tuple[int, ...]
    action_version: str = POLICY_VERSION


def _version(action_version):
    if type(action_version) is not str or action_version != POLICY_VERSION:
        raise InterfaceMismatch("Canonical audit requires its explicit policy coordinate version")


def _fixed_action_to_sim(action_id, context):
    """Private pure conversion of already extracted canonical fixed metadata.

    Every targeted A189 block 1..5 names the same row 0..4 in A146. No function
    from the native/CM coordinate adapter is used to reinterpret these targets.
    """
    if isinstance(action_id, bool) or not isinstance(action_id, Integral):
        raise UnverifiedSemanticsError("Action must be an integer canonical A189 ID")
    action_id = int(action_id)
    if not (0 <= action_id < 110 or action_id == 170):
        raise UnverifiedSemanticsError("Only fixed actions/end are audited; choices and controls are unavailable")
    if 60 <= action_id <= 69 or 100 <= action_id <= 104:
        raise UnverifiedSemanticsError("Canonical sixth target block is reserved; S has five monster rows")

    def slot_target(flags, slot, row):
        if slot >= len(flags) or flags[slot] is None:
            raise IllegalGameAction("Absent current hand/potion slot")
        requires_target = flags[slot]
        if row is None:
            if requires_target:
                raise IllegalGameAction("Targeted action requires an explicit observation monster row")
            return 0
        if not requires_target:
            raise IllegalGameAction("Untargeted action must use its no-target block")
        if not 0 <= row < CANONICAL_ROWS or not context.row_present[row] or not context.row_targetable[row]:
            raise IllegalGameAction("Canonical target row is absent/dead/untargetable")
        return row

    if action_id < 70:
        block, slot = divmod(action_id, 10)
        row = None if block == 0 else block - 1
        sim = 5 * slot + slot_target(context.hand_requires_target, slot, row)
    elif action_id < 105:
        if action_id < 75:
            slot, row = action_id - 70, None
        else:
            row, slot = divmod(action_id - 75, 5)
        sim = 50 + 5 * slot + slot_target(context.potion_requires_target, slot, row)
    elif action_id < 110:
        slot = action_id - 105
        if slot >= len(context.potion_requires_target) or context.potion_requires_target[slot] is None:
            raise IllegalGameAction("Absent current potion slot")
        sim = 75 + slot
    else:
        sim = 80
    if not context.backend_mask[sim]:
        raise IllegalGameAction("Same-frame simulator mask rejects the canonical fixed action")
    return sim


class CanonicalAuditSession(AuditSession):
    """Same-frame, once-only simulator audit; no caller context.

    The inherited constructor verifies the existing audit build/source binding.
    Before any reset/dispatch, this class replaces the interface binding with
    the independent saved policy signature. The legacy step/target guard is
    never invoked. External direct writes to env remain outside this API.
    """
    def __init__(self, backend, *, strict_audit=False):
        super().__init__(backend, strict_audit=strict_audit)
        self.interface = InterfaceSignature.for_policy()
        self._signature_path = Path(__file__).resolve().parents[2] / "contracts/policy_interface_signature.json"
        self._signature_bytes = self._signature_path.read_bytes()
        self.interface.assert_matches(json.loads(self._signature_bytes))

    def _check_signature(self):
        if self._signature_path.read_bytes() != self._signature_bytes:
            raise InterfaceMismatch("Policy interface signature changed during the session")
        self.interface.assert_matches(InterfaceSignature.for_policy().metadata())

    @_serialized
    def frame(self):
        frame = super().frame()
        context = self._canonical_context_from_frame(frame)
        bindings, gaps = dynamic_bindings(frame)
        # Build from the backend's legal bits. Check the reverse formula so
        # an unavailable target or an unknown predicate never disappears.
        for sim, allowed in enumerate(frame.backend_mask[:81]):
            if not allowed:
                continue
            if sim < 50:
                slot, target = divmod(sim, 5)
                targeted = slot < len(context.hand_requires_target) and context.hand_requires_target[slot]
                action = 10 * (target + 1) + slot if targeted else slot
            elif sim < 75:
                slot, target = divmod(sim - 50, 5)
                targeted = slot < len(context.potion_requires_target) and context.potion_requires_target[slot]
                action = 75 + 5 * target + slot if targeted else 70 + slot
            else:
                action = 170 if sim == 80 else 105 + sim - 75
            try:
                checked = _fixed_action_to_sim(action, context)
            except IllegalGameAction:
                continue
            if checked == sim:
                bindings.append(ActionBinding(action, sim, "fixed"))
        pairs = tuple(sorted(bindings, key=lambda binding: binding.policy_id))
        policy_ids = {b.policy_id for b in pairs}
        sim_ids = {b.simulator_id for b in pairs}
        if len(policy_ids) != len(pairs) or len(sim_ids) != len(pairs):
            raise InterfaceMismatch("Distinct legal actions collide in the canonical projection")
        uncovered = tuple(i for i,v in enumerate(frame.backend_mask) if v and i not in sim_ids)
        if uncovered:
            gaps += ("unmapped_simulator_ids:" + ",".join(map(str, uncovered)),)
        complete = not gaps
        return CanonicalAuditFrame(**{field.name: getattr(frame, field.name) for field in fields(AuditFrame)},
            action_bindings=pairs, action_gaps=gaps, full_policy_mask_available=complete,
            policy_mask=tuple(i in policy_ids for i in range(189)) if complete else None)

    @staticmethod
    def _canonical_context_from_frame(frame):
        # Share only independently extracted card/potion predicates. The legacy
        # context's monster_count/original-slot semantics are not used here.
        fixed = AuditSession._fixed_context_from_frame(frame)
        monsters = frame.state.blocks["monsters"]
        if len(monsters) != CANONICAL_ROWS:
            raise InterfaceMismatch("Canonical observation must retain all five monster rows")
        return CanonicalFixedContext(frame.frame_id, fixed.hand_requires_target,
            fixed.potion_requires_target, tuple(row["id"] is not None for row in monsters),
            tuple(row["targetable"] for row in monsters), frame.backend_mask)

    @_serialized
    def fixed_context(self, *, frame_id: str):
        frame = self.frame()
        if type(frame_id) is not str or frame.frame_id != frame_id:
            raise StaleFrameError("Cannot describe an old canonical decision frame")
        return self._canonical_context_from_frame(frame)

    @_serialized
    def step(self, action_id: int, *, frame_id: str, action_version: str):
        _version(action_version)
        before = self.frame()
        if type(frame_id) is not str or before.frame_id != frame_id:
            raise StaleFrameError("Canonical action belongs to a previous/reset decision frame")
        if isinstance(action_id, bool) or not isinstance(action_id, Integral) or not 0 <= action_id < 189:
            raise UnverifiedSemanticsError("Expected a canonical action ID in 0..188")
        action_id = int(action_id)
        if action_id in (174, 175) or 60 <= action_id <= 69 or 100 <= action_id <= 104:
            raise UnverifiedSemanticsError("Reserved canonical action ID")
        binding = next((b for b in before.action_bindings if b.policy_id == action_id), None)
        if binding is None:
            if before.action_gaps and action_id >= 110 and action_id != 170:
                raise UnverifiedSemanticsError("Unbound action at this decision: " + ", ".join(before.action_gaps))
            raise IllegalGameAction("Action is absent from the current canonical decision")
        action = binding.simulator_id
        self._check_signature()
        try:
            self._producer._check()
        except SupplementError as exc:
            raise InterfaceMismatch("Source changed before canonical dispatch: " + str(exc)) from exc
        if self.env.steps != before.engine_steps:
            raise StaleFrameError("Engine advanced before canonical dispatch")
        # Consume the token before attempting the native simulator step, even
        # if that call or the following read fails. No automatic retry.
        self._generation += 1
        if not self.env.step(action):
            raise RuntimeError("Simulator refused the checked action; no retry was sent")
        if self.env.steps != before.engine_steps + 1:
            raise RuntimeError("Expected exactly one consumed canonical audit action")
        return self.frame()
