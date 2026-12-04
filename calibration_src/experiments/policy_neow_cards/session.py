"""Compact policy with the witnessed no-drawback Neow card offer and its settled Leave page."""
from dataclasses import replace
from numbers import Integral
from uuid import uuid4

from experiments.policy_setup_confirmation import CompactPolicySession as PreviousSession
from silent_env.interface import InterfaceMismatch
from silent_env.runtime import StaleFrameError, UnverifiedSemanticsError

VERSION = "silent-compact-neow-card-settlement-v4"
OFFER = "NEOW_CARD_OFFER"
RESULT = "NEOW_CARD_LEAVE"


def require(condition, message):
    if not condition:
        raise InterfaceMismatch(message)


def page(frame, name, values, actions):
    return replace(frame, frame_id=str(uuid4()), page=name, policy_mask=None,
                   state=replace(frame.state, vector=tuple(values)),
                   supported_actions=tuple(i in actions for i in range(189)),
                   action_gaps=("native_neow_card_optional_inputs_unverified",))


def read_offer(packet, metadata):
    base = packet.base
    require(tuple(base[:10]) == (59,66,99,0,1,20,2,0,10,0) and packet.step_count == 1,
            "Unreviewed Neow reward origin")
    rows = metadata["choices"]
    require(len(rows) == 4 and set(i for i,v in enumerate(packet.mask146) if v) == set(range(81,85)),
            "Expected exactly three offered cards and one skip")
    for i,row in enumerate(rows):
        kind = "CARD" if i < 3 else "SKIP"
        require(row["slot"] == i and row["sim_action"] == 81+i and row["kind_name"] == kind
                and row["source_ref"]["container"] == "displayed_reward_actions"
                and row["source_ref"]["public_slot"] == i and row["legal"], "Invalid backing choice")
        if i < 3:
            require(base[322+6*i:328+6*i] == (1,row["card_identity"]["observation_id"],0,0,0,1),
                    "Offered card and verified displayed slot disagree")
    return tuple(tuple(base[322+6*i:328+6*i]) for i in range(3))


class CompactPolicySession(PreviousSession):
    def __init__(self):
        super().__init__()
        self._version_name = VERSION
        self._blessing = None
        self._pending_exit = None

    def _dispatch_reward(self, eid):
        inner = self._delegate
        collector = inner.delegate
        backend = inner._core._session
        require(self._source is inner._current and inner._parent is collector._current
                and collector._source_id == backend._current.frame_id,
                "Neow card page no longer bound to this capture")
        prior = backend._current
        self._current = None
        collector._provider.step(eid)
        collector._transition = (prior, eid, None)
        try:
            parent = collector._capture(inner._core._current)
        finally:
            collector._transition = None
        return self._publish(inner._sync(parent))

    def _offer(self, before, after, bonus):
        inner = self._delegate
        backend = inner._core._session
        packet = inner.delegate._provider.peek()
        rows = read_offer(packet, backend._current.choice_metadata)
        # Keep the public run state. Replace only the page, its rows and their supplement.
        data = list(before.state.vector)
        data[6] = 10  # Native CARD_REWARD overlay used by the ordinary reward adapter.
        data[9] = 0
        data[322:706] = [x for r in rows for x in r] + [0]*366
        data[1769] = 3
        data[2683:2748] = [2] + [0]*64
        data[2968:3114] = [1] + [0]*145
        self._blessing = before
        self._pending_exit = None
        # The native colorless trajectory skipped. Colorless picks still need a receipt.
        actions = {177} if bonus == 6 else {110,111,112,177}
        return self._version(page(after, OFFER, data, actions))

    def _leave(self, before, action):
        rows = before.state.vector[322:340]
        chosen = None if action == 177 else tuple(rows[(action-110)*6+1:(action-110)*6+3])
        result = self._dispatch_reward(84 if chosen is None else 81 + action-110)
        inner = self._delegate
        live = inner._core._current.state.vector
        original = self._blessing.state.vector
        old_deck = original[706:706+int(original[22])*2]
        expected = old_deck + (() if chosen is None else chosen)
        require(live[0:6] == original[0:6] and live[22] == len(expected)//2
                and live[706:898] == expected + (0,)*(192-len(expected)),
                "Card did not settle into the expected deck")
        if chosen is None:
            require(result.page == "DELEGATED" and live[6] == 5, "Skip did not reach the backing map")
            self._pending_exit = None
        else:
            packet = inner.delegate._provider.peek()
            require(live[6] == 2 and live[322:328] == (6,0,0,0,0,1)
                    and set(i for i,v in enumerate(packet.mask146) if v) == {81},
                    "Expected only the simulator's reward completion")
            self._pending_exit = 81
        data = list(original)
        data[322:706] = [8,0,0,0,0,1] + [0]*378
        data[1769] = 1
        data[2683:2748] = [2]+[0]*64
        data[2968:3114] = [2,1]+[0]*144
        data[22] = live[22]
        data[706:898] = live[706:898]
        data[1763] = live[1763]
        data[2586:2683] = live[2586:2683]
        return self._version(page(result, RESULT, data, {110}))

    def step(self, action_id, *, frame_id, action_version):
        with self._lock:
            before = self._current
            if before is None or before.page not in (OFFER, RESULT):
                after = super().step(action_id, frame_id=frame_id, action_version=action_version)
                if before.page == "NEOW_OFFERS" and after.page == "REWARD_UNVERIFIED":
                    offset = 322 + 6*(action_id-110)
                    bonus, cost = before.state.vector[offset+1:offset+3]
                    if bonus in (1,6) and cost == 2:
                        return self._offer(before, after, bonus)
                return after

            if frame_id != before.frame_id or self._source is not self._delegate._current:
                raise StaleFrameError("Current Neow card decision required")
            if type(action_version) is not str or action_version != before.action_version:
                raise InterfaceMismatch("Expected the current A189 version")
            if (not isinstance(action_id, Integral) or isinstance(action_id, bool)
                    or not 0 <= action_id < 189 or not before.supported_actions[action_id]):
                raise UnverifiedSemanticsError("Unavailable Neow card action")
            if before.page == OFFER:
                try:
                    return self._leave(before, int(action_id))
                except Exception:
                    self._current = None
                    raise
            actual = self._source if self._pending_exit is None else self._dispatch_reward(self._pending_exit)
            require(actual.page == "DELEGATED" and actual.state.vector[6] == 5, "Leave did not reach map")
            self._pending_exit = self._blessing = None
            return self._version(actual)
