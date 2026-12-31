"""HAND, reviewed rewards/events and public placement history in one exclusively owned Env."""
from dataclasses import dataclass, replace
from numbers import Integral

from experiments.policy_event_integration.session import EventPolicySession
from experiments.public_action_memory_v1.policy import PublicMemoryProvider
from experiments.public_event_values.projection import IDS
from experiments.reward_ui_adapter.model_env import BINDINGS, NUM_CHOICES, RewardPolicySession
from silent_env.interface import InterfaceMismatch
from silent_env.policy_actions import POLICY_VERSION
from silent_env.runtime import StaleFrameError, UnverifiedSemanticsError

STATE_VERSION = "silent-compact-hand-rewards-events-memory-results-v2-experiment"
OBSERVED_LEAVES = {"Shining Light":1, "Big Fish":0, "World of Goop":0, "The Cleric":2}
EVENT_OFFSET, EVENT_END = 2968, 3114


@dataclass(frozen=True)
class _Origin:
    name: str
    physical: int
    vector: tuple


def _origin(frame, binding):
    if binding is None or binding.operation != "choose_event_option":
        return None
    v = frame.state.vector
    name = next((key for key, eid in IDS.items() if v[9] == eid+1), None)
    if name is None or v[6] != 1 or v[7] or v[EVENT_OFFSET:EVENT_OFFSET+2] != (2,0):
        return None
    slot = binding.choice_row
    if (type(slot) is not int or not 0 <= slot < 16 or binding.simulator_id != 81 + slot
            or v[322+slot*6:328+slot*6] != (8,slot,0,0,0,1)):
        raise InterfaceMismatch("Event button and its same-frame public offer disagree")
    return _Origin(name,slot,v)


def _result_matches(origin, end):
    # Native evidence supports these four physical buttons. Additional relic
    # effects or a different outcome invalidate this experiment's projection.
    v = origin.vector
    if (origin.physical != OBSERVED_LEAVES[origin.name] or end[6] != 5 or end[7]
            or end[1] != v[1] or end[3:6] != v[3:6] or end[8] != v[8]
            or end[10:26] != v[10:26] or end[32:112] != v[32:112] or end[706:898] != v[706:898]):
        return False
    hp, gold = v[0],v[2]
    i = EVENT_OFFSET+2+9*origin.physical
    bits = int(v[i])
    if origin.name == "Big Fish":
        if bits != 8:
            return False
        hp = min(v[1], hp+v[i+4])
    elif origin.name == "World of Goop":
        if bits != 5:
            return False
        hp -= v[i+1]
        gold += v[i+3]
    elif bits != 0:
        return False
    return (end[0], end[2]) == (hp,gold)


def _virtual_result(frame, origin):
    verified = _result_matches(origin,frame.state.vector)
    if verified:
        # Construct from the PREVIOUS public event and the POST-action player
        # totals. None of the next map choices or their coordinate/count metadata
        # may escape while the result dialog is still on screen.
        v = list(origin.vector)
        v[:3] = frame.state.vector[:3]
        v[322:706] = [8,0,0,0,0,1] + [0]*378
        v[NUM_CHOICES] = 1
        at = BINDINGS["offset"]
        v[at:at+BINDINGS["size"]] = [2] + [0]*(BINDINGS["size"]-1)
        v[EVENT_OFFSET:EVENT_END] = [2,1] + [0]*(EVENT_END-EVENT_OFFSET-2)
        gap = "native_event_leave_evidence_temporal_only"
    else:
        # With no public result-page contract, neither the immediately available
        # kernel map nor an unproved player state can be served to a policy.
        v = [0]*3118
        gap = "event_outcome_page_unverified"
    return replace(frame,state=replace(frame.state,vector=tuple(v)), policy_mask=None,
                   supported_actions=tuple(verified and i==110 for i in range(189)),
                   page="EVENT_RESULT" if verified else "EVENT_RESULT_UNVERIFIED", action_gaps=(gap,))


class ComposedPolicySession(RewardPolicySession):
    """Latest opt-in audit facade. An optional delegate may add checked GRID bindings."""
    def __init__(self, delegate=None):
        super().__init__(EventPolicySession() if delegate is None else delegate)
        self._memory = PublicMemoryProvider(self._delegate._session._backend)
        self._reset_request = None
        self._transition = None
        self._grid_origin = None
        self._event_pending = False

    def _state_version(self, source):
        return STATE_VERSION

    def _start(self, request):
        self._transition = self._grid_origin = None
        self._event_pending = False
        self._reset_request = request

    def reset(self, seed, *, ascension=20, final_act=True):
        with self._lock:
            self._start(None)
            return super().reset(seed,ascension=ascension,final_act=final_act)

    def reset_fixture(self, request):
        with self._lock:
            self._start(request)
            return super().reset_fixture(request)

    def _capture(self, source):
        actual = self._delegate._session._current
        context = self._transition
        origin = None
        if actual is None or source.frame_id != actual.frame_id:
            raise StaleFrameError("History requires one authenticated capture")
        if self._memory.source is None or (context is None and not self._event_pending):
            self._memory.reset(actual,fixture=self._reset_request)
        elif context is not None:
            before, eid, origin = context
            if before.frame_id != actual.frame_id:
                if type(eid) is not int or actual.engine_steps != before.engine_steps+1:
                    raise InterfaceMismatch("Public history lacks a unique executed action")
                self._memory.step(before,eid,actual)
            elif eid is not None or before.engine_steps != actual.engine_steps:
                raise InterfaceMismatch("A virtual decision cannot advance public history")
        projected = self._memory.project(source,actual)
        frame = super()._capture(replace(source,state=replace(source.state,vector=projected.vector)))
        if frame.done:
            self._grid_origin = None
        elif origin and source.state.vector[6] == 4:
            # E.g. a Cleric purge. Wait for the real GRID choice and mark the
            # result unverified unless its final effect is explicitly reviewed.
            self._grid_origin = origin
        elif source.state.vector[6] == 5 and (origin or self._grid_origin):
            self._current = _virtual_result(frame, origin or self._grid_origin)
            self._grid_origin = None
            self._event_pending = True
        return self._current

    def step(self, action_id, *, frame_id, action_version):
        with self._lock:
            frame = self._current
            if self._event_pending:
                if frame is None or type(frame_id) is not str or frame.frame_id != frame_id:
                    raise StaleFrameError("Expected unused event result frame")
                if type(action_version) is not str or action_version != POLICY_VERSION:
                    raise InterfaceMismatch("Expected canonical A189 action version")
                if (isinstance(action_id,bool) or not isinstance(action_id,Integral) or action_id != 110
                        or not frame.supported_actions[110]):
                    raise UnverifiedSemanticsError("Only a reviewed event Leave button can be submitted")
                current = self._delegate._current
                if current is None or current.frame_id != self._source_id:
                    raise StaleFrameError("Underlying map changed during result dialog")
                self._provider.peek()  # verifies live base, mask and steps against this frame
                self._current = None
                try:
                    return self._capture(current)
                finally:
                    self._event_pending = False
            previous = self._delegate._session._current
            if frame is None or previous is None or type(action_id) is bool or not isinstance(action_id,Integral):
                return super().step(action_id,frame_id=frame_id,action_version=action_version)
            aid = int(action_id)
            if self._reward is not None:
                _, eid = self._reward._actions.get(aid,(None,None))
                origin = None
            else:
                b = next((binding for binding in previous.bindings if binding.policy_id == aid),None)
                eid = b.simulator_id if b else None
                origin = _origin(frame,b)
            self._transition = (previous,eid,origin)
            try:
                return super().step(aid,frame_id=frame_id,action_version=action_version)
            finally:
                self._transition = None
