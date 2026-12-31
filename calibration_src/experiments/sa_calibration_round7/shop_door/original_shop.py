"""Read an original Courier shelf without requiring exact shadow settlement."""

from dataclasses import replace
from numbers import Integral

from silent_env.policy_actions import POLICY_VERSION
from silent_env.runtime import StaleFrameError, UnverifiedSemanticsError

from ..late_shops.courier.training.session import COURIER, store


PURCHASE_ON_ORIGINAL = "purchase_on_original"


class OriginalPurchaseRequired(UnverifiedSemanticsError):
    """The original game can take this action. Its shadow needs an original receipt."""

    def __init__(self, slot):
        super().__init__(f"Shop slot {slot} requires original settlement")
        self.slot = slot


def frame_key(frame):
    return frame["session"], frame["sequence"], frame["raw_hash"], frame["engine_steps"]


def for_original_frame(frame, sources):
    if frame is None:
        return (), None
    session, sequence, digest, step = key = frame_key(frame)
    if (not isinstance(session, str) or not session or type(sequence) is not int or sequence < 0
            or not isinstance(digest, str) or len(digest) != 64
            or any(ch not in "0123456789abcdef" for ch in digest)
            or type(step) is not int or step < 0):
        raise ValueError("Invalid original shop frame identity")
    return tuple(item["process"] for item in sources if frame_key(item["frame"]) == key), step


def install(engine, source_step):
    inner, source = engine._inner, engine._source
    tracker = engine._courier_reward_process
    match = tracker.match
    if source_step is not None:
        def match_frame(env, vector, backend):
            if env.steps == source_step:
                match(env, vector, backend)
            else:
                tracker.aligned = None
        tracker.match = match_frame

    previous_shelf, previous_step = inner._shelf, inner.step

    def show():
        frame = previous_shelf()
        vector, raw = inner._parent.state.vector, source._current
        if (frame.page != "SHOP_SCREEN" or frame.action_gaps != (store.stock.GAP,)
                or COURIER not in dict(store.stock.relics(vector))
                or not frame.engine_steps == raw.engine_steps == source._env.steps
                or raw.packet_sha256 != raw.choice_metadata["packet_sha256"]):
            return frame
        rows = store.shop_rows(vector)
        rights = store.rights(vector, rows)
        if rights is None:
            return frame
        physical = {(item.choice_row, item.simulator_id) for item in raw.bindings
                    if item.operation == "shop_internal_slot"}
        commands = inner._commands
        for index, (slot, row) in enumerate(rows):
            action, backend_action = 110 + index, 81 + slot
            if (action in commands or row[0] not in (1, 2, 3) or not row[5]
                    or (slot, backend_action) not in physical or not raw.backend_mask[backend_action]):
                continue
            choice = raw.choice_metadata["choices"][slot]
            if (choice["legal"] and choice["described"] and choice["slot"] == slot
                    and choice["sim_action"] == backend_action
                    and choice["source_ref"]["container"] == "displayed_shop_slots"
                    and row[:5] == (choice["kind"], *choice["parameters"])):
                commands[action] = (PURCHASE_ON_ORIGINAL, slot)
        mask = tuple(i in commands for i in range(len(frame.supported_actions)))
        complete = set(commands) == rights
        inner._current = replace(frame, supported_actions=mask,
                                 policy_mask=mask if complete else None,
                                 action_gaps=() if complete else frame.action_gaps)
        return inner._current

    def step(action, *, frame_id, action_version):
        with inner._lock:
            frame = inner._current
            valid = isinstance(action, Integral) and not isinstance(action, bool)
            op = inner._commands.get(action) if valid else None
            if isinstance(op, tuple) and op[0] == PURCHASE_ON_ORIGINAL:
                if frame is None or frame.frame_id != frame_id or inner.delegate._current is not inner._parent:
                    raise StaleFrameError("The original shop frame has changed")
                store.check(action_version == POLICY_VERSION, "The shop action version has changed")
                inner.delegate._provider.peek()
                raise OriginalPurchaseRequired(op[1])
            result = previous_step(action, frame_id=frame_id, action_version=action_version)
            if frame is not None and frame.page == "SHOP_SCREEN" and frame.engine_steps == source_step:
                tracker.native.clear()
                tracker.aligned = None
            return result

    inner._shelf, inner.step = show, step


def original_settlement_actions(engine, frame):
    inner = engine._inner
    if (frame.page != "SHOP_SCREEN" or inner._current is None
            or inner._current.page != frame.page or inner._current.engine_steps != frame.engine_steps):
        return {}
    return {action: slot for action, command in inner._commands.items()
            if isinstance(command, tuple) and command[0] == PURCHASE_ON_ORIGINAL
            for slot in (command[1],)}
