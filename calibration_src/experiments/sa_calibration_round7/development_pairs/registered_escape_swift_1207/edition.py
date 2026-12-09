"""Verify the held Swift Potion slot on the original empty escape reward page."""

from dataclasses import replace
from types import SimpleNamespace

from experiments.reward_discard193.session import DiscardReward
from experiments.reward_ui_adapter.adapter import RewardSession
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from silent_env.observation import schema
from ...selection_inventory.smoke_clock.session import TimedEscape
from ..registered_byrd_horn_1207 import edition as baseline
from ..registered_rewards_and_guardian.composition import compose
from ..registered_three_shapes import core_entry


SWIFT = schema()["enums"]["Potion"]["SWIFT_POTION"] + 1
RING = schema()["enums"]["RelicId"]["RING_OF_THE_SNAKE"] + 1
EMPTY = (6, 0, 0, 0, 0, 1)
DISCARD = 106
WIRE = 76
INVENTORY_GAPS = frozenset({"native_reward_legal_oracle_partial", "inventory_or_claim_actions_unverified",
                            "real_reward_inventory_actions_lack_verified_transitions"})


class SwiftEscapeReward(DiscardReward):
    pass


def escape_timer(owner):
    while owner is not None:
        if isinstance(owner, TimedEscape):
            return owner
        members = vars(owner)
        owner = next((members[key] for key in ("delegate", "base", "owner", "_owner") if key in members), None)
    raise ValueError("Expected the signed escape timer")


def install(owner):
    timer = escape_timer(owner)
    engine = timer.engine
    stack = engine._inner.delegate
    capture = stack._capture

    def publish(source):
        frame = capture(source)
        holder = stack._reward
        if timer.waiting and frame.page == "COMBAT_REWARD" and type(holder) is RewardSession:
            packet = holder._packet
            env = engine._source._env
            v = packet.base
            if (holder._active and not packet.event and packet == holder._provider.peek()
                    and packet.step_count == source.engine_steps
                    and v[4:10] == (1, 20, 2, 0, 5, 0) and v[16:22] == (2, 0, SWIFT, 0, 0, 0)
                    and v[23] == 1 and v[32:34] == (RING, 0) and not any(v[34:112])
                    and v[322:328] == EMPTY and not any(v[328:706])
                    and tuple(env.observe()) == v and holder._actions == {171: ("proceed", 81)}):
                checked = SwiftEscapeReward(holder, stack._delegate)
                if checked._bindings() == {DISCARD: ("discard", WIRE)}:
                    trial = env.clone()
                    if trial.is_valid(WIRE) and trial.step(WIRE) and tuple(trial.observe()) == v[:18] + (0,) + v[19:]:
                        stack._reward = checked
                        frame = capture(source)
        holder = stack._reward
        if type(holder) is SwiftEscapeReward and frame.page == "COMBAT_REWARD":
            policy = holder.frame().policy
            actions = {aid for aid, enabled in enumerate(frame.supported_actions) if enabled}
            if (not policy.unknown_actions and not set(frame.action_gaps) - INVENTORY_GAPS
                    and actions == set(holder._actions) and actions in ({171}, {171, DISCARD})):
                frame = stack._current = replace(frame, policy_mask=frame.supported_actions, action_gaps=())
        return frame

    stack._capture = publish
    return owner


session = SimpleNamespace(install=install, install_engine=lambda engine: engine)
wrap = bind(core_entry.wrap, session=session, TAG="+empty-escape-swift-discard-v1",
            FILES=("development_pairs/registered_escape_swift_1207/edition.py",))
runtime, geometry, SilentA20 = compose(baseline.baseline.parent_geometry, baseline.baseline.rules + (baseline.wrap, wrap))
make_engine, make_session = runtime.make_engine, runtime.make_session
interface_signature, checks = runtime.interface_signature, runtime.checks
