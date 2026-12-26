"""Audit-only wiring to the pinned compiled engine; no training approval implied."""
from dataclasses import dataclass
from hashlib import sha256
import json
from uuid import uuid4
from numbers import Integral
from pathlib import Path
from functools import wraps
from threading import RLock
from collections.abc import Mapping
from .actions import ActionContext, a189_to_sim
from .backend_registry import load_backend_registry
from .interface import InterfaceSignature, InterfaceMismatch
from .observation import schema, BASE_DIMENSION, BASE_OBS_VERSION, ObservationError
from .supplement_producer import SupplementProducer, SupplementError, FrameSupplement


class StaleFrameError(ValueError):
    pass


class UnverifiedSemanticsError(ValueError):
    pass


def _serialized(method):
    """Serialize public session operations, including the frame-token claim."""
    @wraps(method)
    def call(self, *args, **kwargs):
        with self._lock:
            return method(self, *args, **kwargs)
    return call


@dataclass(frozen=True)
class AuditFrame:
    frame_id: str
    state: object
    backend_mask: tuple[int, ...]
    done: bool
    won: bool
    lost: bool
    floor: int
    engine_steps: int
    supplement: FrameSupplement


class AuditSession:
    """A step executes once after exact-frame and current-mask checks.

    Fixed-action context is independently extracted from the current base.
    Dynamic choices/controls remain blocked until their trusted producer exists.
    This class deliberately never invents screen/control equivalence. Returned
    vectors are current candidate-width vectors with source-bound supplements
    and explicit unknowns. There is no dynamic-action or training admission.
    """
    def __init__(self, backend, *, strict_audit=False):
        self._lock = RLock()
        self.backend = backend
        try:
            self._producer = SupplementProducer(strict_audit=strict_audit)
        except SupplementError as exc:
            raise InterfaceMismatch("Supplement source binding failed: " + str(exc)) from exc
        if backend is not self._producer.backend:
            raise InterfaceMismatch("Session backend must be the producer's verified extension module")
        self.build_receipt = self._producer.receipt
        if (backend.OBS_SIZE, backend.N_ACTIONS, backend.OBS_VERSION) != (1761, 146, BASE_OBS_VERSION):
            raise InterfaceMismatch("Unexpected backend observation/action layout")
        self.card_alignment = load_backend_registry(module=backend)
        self.interface = InterfaceSignature.current()
        self._signature_path = Path(__file__).resolve().parents[2] / "contracts/interface_signature.json"
        self._signature_bytes = self._signature_path.read_bytes()
        self.interface.assert_matches(json.loads(self._signature_bytes))
        self.env = backend.Env()
        self._session = uuid4().hex
        self._generation = 0
        self._started = False

    def _check_signature(self):
        if self._signature_path.read_bytes() != self._signature_bytes:
            raise InterfaceMismatch("Interface signature changed during the session")
        self.interface.assert_matches(InterfaceSignature.current().metadata())

    @_serialized
    def reset(self, seed: int):
        if type(seed) is not int or not 0 <= seed < 2**64:
            raise ValueError("seed must be an unsigned 64-bit integer")
        self._check_signature()
        try:
            self._producer._check()
        except SupplementError as exc:
            raise InterfaceMismatch("Supplement source drift: " + str(exc)) from exc
        self._generation += 1
        self._started = False
        self.env.reset(seed, 20, True, "SILENT")
        self._started = True
        return self.frame()

    @_serialized
    def frame(self):
        if not self._started:
            raise RuntimeError("reset required")
        self._check_signature()
        try:
            supplement = self._producer.capture(self.env)
            state = supplement.decode()
        except (SupplementError, ObservationError) as exc:
            raise InterfaceMismatch("Same-frame supplement acquisition failed: " + str(exc)) from exc
        if len(supplement.base) != BASE_DIMENSION:
            raise InterfaceMismatch("Backend returned a different observation width")
        raw_mask = supplement.mask
        if len(raw_mask) != 146 or any(not isinstance(x, Integral) or x not in (0, 1) for x in raw_mask):
            raise InterfaceMismatch("Backend returned a malformed legal-action mask")
        mask = tuple(int(x) for x in raw_mask)
        outcome = schema()["enums"]["GameOutcome"]
        reported = state.blocks["global"][0]["outcome"]
        if ((bool(self.env.done) != (reported != outcome["UNDECIDED"])) or
                (bool(self.env.won) != (reported == outcome["PLAYER_VICTORY"])) or
                (bool(self.env.lost) != (reported == outcome["PLAYER_LOSS"])) or
                (self.env.done and any(mask)) or (not self.env.done and not any(mask))):
            raise InterfaceMismatch("Terminal flags, state outcome and legal mask disagree")
        engine_steps = supplement.diagnostic_receipt["engine_steps"]
        if self.env.steps != engine_steps:
            raise StaleFrameError("Engine advanced while constructing a frame")
        # Bind extras and the full same-call metadata, not merely base/mask.
        binding = (self._session, self._generation, engine_steps,
                   supplement.diagnostic_receipt["packet_sha256"], state.vector, mask)
        frame_id = sha256(json.dumps(binding, separators=(",", ":")).encode()).hexdigest()
        return AuditFrame(frame_id, state, mask, bool(self.env.done), bool(self.env.won),
                          bool(self.env.lost), int(self.env.floor), engine_steps, supplement)

    @_serialized
    def step(self, action_id: int, *, frame_id: str, context: ActionContext):
        before = self.frame()
        if type(frame_id) is not str or before.frame_id != frame_id:
            raise StaleFrameError("Action context belongs to a previous/reset decision frame")
        if type(context) is not ActionContext:
            raise UnverifiedSemanticsError("An explicit current ActionContext is required")
        if isinstance(action_id, bool) or not isinstance(action_id, Integral) or not (0 <= action_id < 110 or action_id == 170):
            raise UnverifiedSemanticsError("Dynamic choices/controls await an independently bound semantic producer")
        expected_context = self._fixed_context_from_frame(before)
        if context != expected_context:
            raise UnverifiedSemanticsError("Context target/slot/screen metadata differs from current engine frame")
        self._check_legacy_target_order(action_id, before)
        action = a189_to_sim(action_id, expected_context)
        self._check_signature()
        try:
            self._producer._check()
        except SupplementError as exc:
            raise InterfaceMismatch("Source changed before dispatch: " + str(exc)) from exc
        if self.env.steps != before.engine_steps:
            raise StaleFrameError("Engine advanced before dispatch")
        # Once dispatch starts, this token is consumed even if dispatch raises
        # or the post-action observation fails. Never retry using its old frame.
        self._generation += 1
        if not self.env.step(action):
            raise RuntimeError("Engine refused a validated action; no retry was sent")
        if self.env.steps != before.engine_steps + 1:
            raise RuntimeError("Expected exactly one consumed environment action")
        return self.frame()

    @_serialized
    def fixed_context(self, *, frame_id: str):
        frame = self.frame()
        if type(frame_id) is not str or frame.frame_id != frame_id:
            raise StaleFrameError("Cannot bind an old decision frame")
        return self._fixed_context_from_frame(frame)

    @staticmethod
    def _check_legacy_target_order(action_id, frame):
        """Legacy physical targets are safe only under complete identity order.

        No target rebinding is attempted here. Canonical policy dispatch is a
        separate contract; untargeted actions do not depend on this identity.
        """
        if not (10 <= action_id <= 69 or 75 <= action_id <= 104):
            return
        metadata = frame.supplement.diagnostic_receipt.get("adapter_metadata")
        if not isinstance(metadata, Mapping) or set(metadata) != {"schema", "in_battle", "game_count", "game_slots"}:
            raise UnverifiedSemanticsError("Complete same-frame monster order is required for legacy targets")
        count, slots = metadata["game_count"], metadata["game_slots"]
        actual_count = frame.state.extra_groups["counts"]["value"]["monsters"]
        if (metadata["schema"] != "silent-adapter-metadata-v1" or type(metadata["in_battle"]) is not bool or
                metadata["in_battle"] is not True or not frame.state.blocks["global"][0]["in_battle"] or
                type(count) is not int or not 0 <= count <= 6 or
                type(actual_count) is not int or not 0 <= actual_count <= 5 or count != actual_count or
                not isinstance(slots, (tuple, list)) or len(slots) != count or
                any(type(slot) is not int or not 0 <= slot < actual_count for slot in slots) or
                tuple(slots) != tuple(range(actual_count))):
            raise UnverifiedSemanticsError("Legacy physical target slots are not a complete identity mapping; no action sent")

    @staticmethod
    def _fixed_context_from_frame(frame):
        blocks = frame.state.blocks
        g = blocks["global"][0]
        battle = g["in_battle"]
        hand = tuple(row["requires_target"] for row in blocks["hand"] if row["id"] is not None)
        potions = schema()["enums"]["Potion"]
        targeted = {potions[k] for k in ("FEAR_POTION", "FIRE_POTION", "POISON_POTION", "WEAK_POTION")}
        flags = tuple(None if g[f"potion_{i}"] is None else g[f"potion_{i}"] in targeted
                      for i in range(g["potion_capacity"]))
        monsters = max((i+1 for i, row in enumerate(blocks["monsters"]) if row["id"] is not None), default=0)
        screen = ("COMBAT" if blocks["player"][0]["input_state"] == 1 else "BATTLE_SELECTION") if battle else "OUT_OF_COMBAT"
        return ActionContext(screen, frame.backend_mask, hand_requires_target=hand,
                             potion_requires_target=flags, monster_count=monsters)
