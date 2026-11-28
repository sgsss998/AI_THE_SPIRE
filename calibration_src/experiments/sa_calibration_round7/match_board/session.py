"""Keep the matching table playable with reviewed relics and physical belt slots."""
from dataclasses import replace
from numbers import Integral

from experiments.common_relic193.rules import relic_id
from experiments.match_play193 import session as original
from silent_env.interface import InterfaceMismatch
from silent_env.runtime import StaleFrameError, UnverifiedSemanticsError

EXTRA_RELICS = {relic_id(s) for s in (
    "PANDORAS_BOX","ECTOPLASM","SHOVEL","ODDLY_SMOOTH_STONE","STONE_CALENDAR",
)}


def drops(raw):
    return {b.policy_id:b.simulator_id for b in raw.bindings
            if 105 <= b.policy_id < 110 and b.operation == "fixed"
            and b.simulator_id == 75+b.policy_id-105 and raw.backend_mask[b.simulator_id]}


class MatchInventoryMixin:
    def _start_match(self, previous, frame):
        started = super()._start_match(previous, frame)
        if started is not frame or previous is None:
            return started
        v = frame.state.vector
        raw = self._raw
        if (previous.state.vector[6] != 5 or frame.page != "DELEGATED" or frame.done
                or v[5:10] != (20,1,0,3,original.EVENT) or raw is not self._source._current
                or raw.state.vector != v or not 0 < v[22] < 96 or len(original.deck(v)) != v[22]
                or not v[23] or any(i not in original.RELICS | EXTRA_RELICS for i in v[32:112:2] if i)):
            return frame
        available = {i for i,b in enumerate(frame.supported_actions) if b}
        if available != set(drops(raw)):
            return frame
        first = original.read_board(raw, 5)
        if first.first is not None or any(first.card_ids) or first.selectable != tuple(range(12)):
            return frame
        self._match_game = original.Match(raw, frame, original.INTRO, 5, tuple(v[6:10]))
        return self._match_frame()

    def _match_frame(self):
        frame = super()._match_frame()
        game = self._match_game
        if not any(frame.state.vector[17:22]):
            return frame
        allowed = drops(game.raw)
        mask = list(frame.supported_actions)
        for action in allowed:
            mask[action] = True
        # Belt drinks have their own original legality rules. Keep the historical
        # incomplete marker for occupied belts until those choices are verified.
        self._current = replace(frame,supported_actions=tuple(mask))
        return self._current

    def step(self, action_id, *, frame_id, action_version):
        with self._lock:
            m = getattr(self, "_match_game", None)
            if m is None or action_id not in range(105,110):
                return super().step(action_id,frame_id=frame_id,action_version=action_version)
            frame = self._current
            if frame is None or frame_id != frame.frame_id or self._raw is not m.raw or self._source._env.steps != frame.engine_steps:
                raise StaleFrameError("The matching decision has changed")
            if isinstance(action_id,bool) or not isinstance(action_id,Integral) or action_version != frame.action_version:
                raise InterfaceMismatch("Expected this matching table's A193 action")
            allowed = drops(m.raw)
            if not frame.supported_actions[action_id] or action_id not in allowed:
                raise UnverifiedSemanticsError("No bottle in the selected slot")
            slot = 17 + action_id-105
            before = m.raw
            eid = allowed[action_id]
            if not self._source._env.step(eid):
                raise InterfaceMismatch("Discarding the selected bottle failed")
            raw, kernel_frame = self._refresh(before,eid)
            a,b = before.raw_base,raw.raw_base
            if (not a[slot] or b[slot] or a[:slot] != b[:slot] or a[slot+1:26] != b[slot+1:26]
                    or a[32:898] != b[32:898] or raw.engine_steps != before.engine_steps+1):
                raise InterfaceMismatch("Discard changed the board, inventory or a different bottle")
            m.raw, m.kernel_frame = raw, kernel_frame
            return self._match_frame()
