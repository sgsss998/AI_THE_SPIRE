"""The boss chest can be opened, closed without taking a relic, and left unopened."""
from numbers import Integral

from experiments.policy_neow_cards.session import require
from silent_env.action193 import ACTION_COUNT, POLICY_VERSION
from silent_env.interface import InterfaceMismatch
from silent_env.runtime import StaleFrameError, UnverifiedSemanticsError

ROOM = "BOSS_CHEST_ROOM"
PICKER = "BOSS_RELIC_PICKER"


def offered(engine, frame):
    raw = engine._raw
    if raw is None or raw is not engine._source._current or frame.done or raw.engine_steps != frame.engine_steps:
        return False
    if frame.state.vector[6:10] != (3,0,8,0) or frame.state.vector[4] not in (1,2):
        return False
    rows = raw.choice_metadata.get("choices", ())
    return (len(rows) == 4 and
            all(row["source_ref"]["container"] == "displayed_boss_relic_options"
                and row["source_ref"]["public_slot"] == i and row["sim_action"] == 81+i
                and row["kind_name"] == ("RELIC" if i < 3 else "SKIP")
                and row["legal"] and raw.backend_mask[81+i] for i,row in enumerate(rows))
            and {i for i,x in enumerate(frame.supported_actions) if x and i>=110} == {110,111,112}
            and set(frame.action_gaps) == {"boss_chest_skip_and_proceed_are_separate","unmapped_simulator_ids:84"})


class BossChestMixin:
    def _chest_view(self, kernel, page):
        self._boss_kernel = kernel
        self._boss_raw = self._raw
        v = list(kernel.state.vector)
        belt = [i for i in range(110) if kernel.supported_actions[i]]
        if page == ROOM:
            v[6] = 6
            v[322:706] = [12,0,0,0,0,1,6,0,0,0,0,1] + [0]*372
            v[1769] = 2
            controls = [110,171]
        else:
            controls = [110,111,112,177]
        return self._remove_publish(kernel,v,page,belt+controls,complete=True)

    def step(self, action_id, *, frame_id, action_version):
        with self._lock:
            current = self._current
            if current is None or current.page not in (ROOM,PICKER):
                frame = super().step(action_id,frame_id=frame_id,action_version=action_version)
                return self._chest_view(frame,ROOM) if offered(self,frame) else frame
            raw = self._boss_raw
            if (frame_id != current.frame_id or raw is not self._raw or raw is not self._source._current
                    or raw.engine_steps != self._source._env.steps):
                raise StaleFrameError("The boss chest decision has changed")
            if action_version != POLICY_VERSION:
                raise InterfaceMismatch("Expected this boss chest's A193 interface")
            if (isinstance(action_id,bool) or not isinstance(action_id,Integral)
                    or not 0<=action_id<ACTION_COUNT or not current.supported_actions[action_id]):
                raise UnverifiedSemanticsError("No such control on this boss chest screen")
            kernel = self._boss_kernel
            if current.page == ROOM and action_id == 110:
                return self._chest_view(kernel,PICKER)
            if current.page == PICKER and action_id == 177:
                return self._chest_view(kernel,ROOM)
            if current.page == ROOM and action_id == 171:
                require(self._source._env.is_valid(84), "The unopened chest no longer has an exit")
                require(self._source._env.step(84), "Leaving the unopened boss chest failed")
                after, frame = self._refresh(raw,84)
                v, w = raw.raw_base, after.raw_base
                require(after.engine_steps == raw.engine_steps+1 and w[4] == v[4]+1 and w[6] == 5
                        and v[1:3] == w[1:3] and v[22:24] == w[22:24] and v[706:898] == w[706:898],
                        "The next act must start without taking a boss relic")
                return frame
            self._current = kernel
            frame = super().step(action_id,frame_id=kernel.frame_id,action_version=action_version)
            return self._chest_view(frame,current.page) if offered(self,frame) else frame
