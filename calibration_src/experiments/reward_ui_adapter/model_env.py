"""Page-faithful A189 facade for the actual isolated pybind PolicySession.

A frame UUID is a driver handle. Only state.vector and an explicitly admitted
policy_mask belong at the model boundary. The driver holds the flat C++ frame.
"""
from dataclasses import dataclass
from numbers import Integral
from threading import RLock
from uuid import uuid4

from experiments.hand_binding_v3.hand_binding import Candidate
from experiments.hand_binding_v3.model_env import PolicySession, _model_frame
from silent_env.interface import InterfaceMismatch
from silent_env.observation import schema
from silent_env.policy_actions import POLICY_VERSION
from silent_env.runtime import StaleFrameError, UnverifiedSemanticsError

from .adapter import END, MAP, OVERVIEW, START, WIDTH, Exit, Packet, RewardSession, Unsupported


UI_VERSION = "silent-compact-monster-reward-pages-v1"
ALL_UNKNOWN = (False,) * 189
SPECS = {entry["name"]: entry for entry in schema()["extra_blocks"]}
COUNTS = SPECS["counts"]
BINDINGS = SPECS["choice_bindings"]
NUM_CHOICES = COUNTS["offset"] + 1 + COUNTS["fields"].index("choices")
RING = schema()["enums"]["RelicId"]["RING_OF_THE_SNAKE"]


@dataclass(frozen=True)
class ModelFrame:
    frame_id: str
    state: Candidate
    # A missing complete mask is kept distinct from the subset safe to dispatch.
    policy_mask: tuple | None
    supported_actions: tuple
    action_gaps: tuple
    page: str
    done: bool
    engine_steps: int
    action_version: str = POLICY_VERSION
    training_eligible: bool = False


def public_reward_vector(source_vec, view):
    """Overwrite every reward-dependent base/supplement slot, including counts."""
    if len(source_vec) != 3118 or len(view.base1761) != 1761:
        raise InterfaceMismatch("Expected compact base and supplement geometry")
    if source_vec[COUNTS["offset"]] != 2:
        raise InterfaceMismatch("Unknown choice container size in this backend")
    data = list(source_vec)
    data[:1761] = view.base1761
    # The native dedicated leave/skip button is not a displayed choice. A row
    # marked as remembered on the overview is also not an active choice.
    rows = [view.base1761[i:i+WIDTH] for i in range(START, END, WIDTH)]
    data[NUM_CHOICES] = sum(bool(r[0]) and not r[4] for r in rows)
    start, size = BINDINGS["offset"], BINDINGS["size"]
    # No reward entry is a pointer to an existing public pile card.
    data[start:start+size] = [2] + [0] * (size-1)
    return tuple(data)


def unavailable_reward_vector(source):
    # Unsupported reward layouts cannot be forwarded with flat offers, the
    # flat domain size, the raw action language, or a reason revealing contents.
    vec = list(source.state.vector)
    vec[START:END] = [0] * (END-START)
    vec[1761:] = [0] * (len(vec)-1761)
    return tuple(vec)


class _PolicyProvider:
    """Private bridge to the exact Env and public probe owned by PolicySession."""
    def __init__(self, delegate):
        self.delegate = delegate
        self.backend = delegate._session

    def peek(self):
        with self.delegate._lock, self.backend._lock:
            frame = self.delegate._current
            source = self.backend._current
            if frame is None or source is None or frame.frame_id != source.frame_id:
                raise StaleFrameError("Backend was advanced outside the UI session")
            # Inspect the live read-only public export, including the backing slots
            # suppressed in S. Never use a stored frame to dispatch on another Env.
            export = self.backend._probe.inspect_env(self.backend._env)
            steps = export["frame"]["engine_steps"]
            mask = tuple(map(int, export["mask146"]))
            base = tuple(map(float, export["base1761"]))
            if (export["schema"] != "silent-public-probe-v2" or export["training_eligible"] is not False
                    or steps != source.engine_steps or steps != self.backend._env.steps
                    or base != source.raw_base or mask != source.backend_mask):
                raise StaleFrameError("Pinned public probe and current capture disagree")
            relic_ids = tuple(r["id"] for r in source.storage_state.blocks["relics"] if r["id"] is not None)
            relics = tuple("Ring of the Snake" if r == RING else f"other:{r}" for r in relic_ids)
            return Packet(steps, base, mask, relics, event=base[9] != 0)

    def step(self, eid):
        # The legacy PolicySession intentionally lacks a flat card-pick binding
        # at a composite reward. Submit only the public UI mapper's same-frame
        # backing row; then rebuild both normal backend and delegate captures.
        with self.delegate._lock, self.backend._lock:
            old = self.peek()
            row = eid-81
            if (not 0 <= row < 64 or not old.mask146[eid]
                    or not self.backend._env.is_valid(eid)):
                raise UnverifiedSemanticsError("Stale backing choice")
            ref = self.backend._current.choice_metadata["choices"][row]
            if (ref["source_ref"]["container"] != "displayed_reward_actions"
                    or ref["sim_action"] != eid or ref["slot"] != row or not ref["legal"]):
                raise UnverifiedSemanticsError("Unverified reward source slot")
            self.delegate._current = self.backend._current = None
            if not self.backend._env.step(eid) or self.backend._env.steps != old.step_count+1:
                raise RuntimeError("Reward dispatch did not advance once")
            source = self.backend._capture()
            projector = getattr(self.delegate, "project_captured", _model_frame)
            self.delegate._current = projector(source)
            return self.peek()


class RewardPolicySession:
    """Owns one delegate exclusively. Unknown reward layouts expose no raw choices."""
    def __init__(self, delegate=None):
        self._delegate = PolicySession() if delegate is None else delegate
        self._provider = _PolicyProvider(self._delegate)
        self._lock = RLock()
        self._reward = self._current = None

    def reset(self, seed, *, ascension=20, final_act=True):
        with self._lock:
            self._reward = self._current = None
            return self._capture(self._delegate.reset(seed, ascension=ascension, final_act=final_act))

    def reset_fixture(self, request):
        with self._lock:
            self._reward = self._current = None
            return self._capture(self._delegate.reset_fixture(request))

    def _state_version(self, source):
        return UI_VERSION + "+" + source.state.state_version

    def _capture(self, source):
        if source.done or source.state.vector[6] != OVERVIEW:
            self._reward = None
            verified = {b.policy_id for b in source.action_bindings}
            permitted = tuple(i in verified for i in range(189))
            vec = source.state.vector
            page = "DELEGATED"
            mask, gaps = source.policy_mask, tuple(source.action_gaps)
        else:
            if self._reward is None:
                try:
                    self._reward = RewardSession(self._provider)
                except Unsupported:
                    pass  # Never fall back to the legacy flat reward observation.
            if self._reward is None:
                vec = unavailable_reward_vector(source)
                page = "REWARD_UNVERIFIED"
                permitted, mask = ALL_UNKNOWN, None
                gaps = ("reward_page_semantics_unverified",)
            else:
                view = self._reward.frame().policy
                vec = public_reward_vector(source.state.vector, view)
                page, permitted = view.page, tuple(map(bool, view.mask189))
                # The independent native oracle is still partial on reward pages.
                # The executable/visible subset does not certify all 189 negatives.
                mask, gaps = None, ("native_reward_legal_oracle_partial",)
                if view.unknown_actions:
                    gaps += ("inventory_or_claim_actions_unverified",)
        state = Candidate(self._state_version(source), tuple(vec))
        self._source_id = source.frame_id
        self._current = ModelFrame(str(uuid4()), state, mask, permitted, gaps, page, source.done, source.engine_steps)
        return self._current

    def step(self, action_id, *, frame_id, action_version):
        with self._lock:
            frame = self._current
            if frame is None or frame.frame_id != frame_id or type(frame_id) is not str:
                raise StaleFrameError("Use the current, unused public decision frame")
            if action_version != POLICY_VERSION or type(action_version) is not str:
                raise InterfaceMismatch("Expected canonical A189 action version")
            if (isinstance(action_id, bool) or not isinstance(action_id, Integral)
                    or not 0 <= action_id < 189 or not frame.supported_actions[action_id]):
                raise UnverifiedSemanticsError("No verified binding for this action")
            if self._delegate._current is None or self._delegate._current.frame_id != self._source_id:
                raise StaleFrameError("Delegate capture changed since public decision")
            self._current = None
            if self._reward is None:
                source = self._delegate._current
                if source is None:
                    raise StaleFrameError("Delegate no longer has this frame")
                source = self._delegate.step(int(action_id), frame_id=source.frame_id, action_version=action_version)
            else:
                result = self._reward.step(int(action_id), token=self._reward.frame().token)
                source = self._delegate._current
                if isinstance(result, Exit):
                    if source.state.vector[6] != MAP:
                        raise InterfaceMismatch("Expected map after ordinary combat rewards")
                    self._reward = None
            return self._capture(source)
