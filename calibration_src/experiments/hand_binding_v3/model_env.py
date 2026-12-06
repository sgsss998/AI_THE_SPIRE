"""Versioned S3118/A189 audit session on the isolated stable-slot Python simulator."""
from dataclasses import dataclass, replace
from numbers import Integral
from threading import RLock
from types import SimpleNamespace

from experiments.policy_backend_hand_order.candidate import CandidateSession, INTERFACE as BACKEND_INTERFACE
from silent_env.canonical_choices import ActionBinding
from silent_env.interface import InterfaceMismatch
from silent_env.policy_actions import POLICY_VERSION
from silent_env.runtime import StaleFrameError, UnverifiedSemanticsError

from .hand_binding import Candidate, Layout, layout_from_candidate, project


@dataclass(frozen=True)
class PolicyFrame:
    frame_id: str
    state: Candidate
    action_bindings: tuple[ActionBinding, ...]
    policy_mask: tuple[bool, ...] | None
    action_gaps: tuple[str, ...]
    done: bool
    engine_steps: int
    packet_sha256: str
    action_version: str = POLICY_VERSION
    training_eligible: bool = False


def _model_frame(source):
    if (source.interface != BACKEND_INTERFACE or source.training_eligible
            or source.storage_state.base != source.raw_base):
        raise InterfaceMismatch("Expected one audit capture from the isolated stable-slot simulator")
    order = source.hand_order
    supplied = Layout(order.remaining, order.selected) if order.active else None
    original = SimpleNamespace(state=source.storage_state, supplement=SimpleNamespace(
        choice_metadata=source.choice_metadata,
        expectation=SimpleNamespace(packet_sha256=source.packet_sha256)))
    state = project(original, supplied)
    layout = layout_from_candidate(state) if order.active else None
    if layout != supplied:
        raise InterfaceMismatch("S3118 cannot recover this frame's HAND coordinates")
    bindings = []
    for b in source.bindings:
        if layout is not None and b.operation in ("select_hand_card", "unselect_hand_card", "confirm_hand_selection"):
            if layout.a146(b.policy_id) != b.simulator_id:
                raise InterfaceMismatch("Model-visible HAND order and executable target disagree")
            if b.choice_row is not None:
                slot = b.simulator_id - 81
                if order.all[b.choice_row] != slot:
                    raise InterfaceMismatch("Display-coordinate source row disagrees with stable slot")
                # v3 keeps base1761 on backing coordinates, so its choice row is the backing slot.
                b = replace(b, choice_row=slot)
        bindings.append(b)
    decisions = {b.policy_id for b in bindings}
    mask = None
    if not source.gaps:
        if {b.simulator_id for b in bindings} != {i for i, bit in enumerate(source.backend_mask) if bit}:
            raise InterfaceMismatch("Source marked an incomplete set of actions complete")
        mask = tuple(i in decisions for i in range(189))
    return PolicyFrame(source.frame_id, state, tuple(bindings), mask, source.gaps,
                       source.done, source.engine_steps, source.packet_sha256)


class PolicySession:
    """reset(seed) starts a Silent run. Each step consumes exactly its observed frame."""
    def __init__(self):
        self._session = CandidateSession()
        self._current = None
        self._lock = RLock()

    def reset(self, seed, *, ascension=20, final_act=True):
        with self._lock:
            self._current = None
            self._current = _model_frame(self._session.reset(seed, ascension=ascension, final_act=final_act))
            return self._current

    def reset_fixture(self, request):
        with self._lock:
            self._current = None
            self._current = _model_frame(self._session.reset_fixture(request))
            return self._current

    def step(self, action_id, *, frame_id, action_version):
        with self._lock:
            frame = self._current
            if frame is None or type(frame_id) is not str or frame_id != frame.frame_id:
                raise StaleFrameError("Supply the unused current frame ID")
            if type(action_version) is not str or action_version != POLICY_VERSION:
                raise InterfaceMismatch("Supply the canonical A189 coordinate version")
            if isinstance(action_id, bool) or not isinstance(action_id, Integral):
                raise UnverifiedSemanticsError("Expected an integer A189 action")
            if not any(binding.policy_id == action_id for binding in frame.action_bindings):
                raise UnverifiedSemanticsError("No same-frame binding for this action")
            self._current = None
            self._current = _model_frame(self._session.step(int(action_id), frame_id=frame_id))
            return self._current
