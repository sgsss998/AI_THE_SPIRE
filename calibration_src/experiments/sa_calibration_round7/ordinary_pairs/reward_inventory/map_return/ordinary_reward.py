"""Reopen still-claimable ordinary Act I rewards from their original map."""

from dataclasses import dataclass, replace
from functools import lru_cache
from numbers import Integral
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from uuid import uuid4

from experiments.hand_binding_v3.model_env import _model_frame
from experiments.reward_ui_adapter.adapter import require
from silent_env.interface import InterfaceMismatch
from silent_env.runtime import StaleFrameError
from silent_env.observation import schema

from ....bonfire_offerings import Session
from ....death_family.thief_rewards.observation.build import build
from ....opening_inventory import version
from ....reward_family.ordinary_belt import OrdinaryBelt, project as reward_controls
from .session import buttons

TAG = "+r7-ordinary-reward-map-return-v3"
SOURCE = Path(__file__).with_name("ordinary_room.cpp")
PROCEED, RETURN = 171, 176
CHOICES_START, CHOICES_END, CHOICE_WIDTH = 322, 706, 6
MAP_MEMORY_ROWS = 6
MAP_MEMORY_START = CHOICES_END - MAP_MEMORY_ROWS * CHOICE_WIDTH
BELT_START, BELT_END, DISCARD_FIRST = 17, 22, 105
OBSERVED_POTIONS = {0, *(schema()["enums"]["Potion"][key] + 1 for key in ("ENERGY_POTION", "SWIFT_POTION"))}
FILES = ("ordinary_pairs/reward_inventory/map_return/ordinary_reward.py",
         "ordinary_pairs/reward_inventory/map_return/ordinary_room.cpp")


@dataclass(frozen=True)
class PendingReward:
    env: object
    inventory: tuple
    holder: OrdinaryBelt
    visible_rows: tuple


@lru_cache(maxsize=1)
def kernel():
    with TemporaryDirectory() as folder:
        return build(folder, SOURCE, "_r7_ordinary_reward_map")


def pending_on_leave(engine, frame):
    if (frame is None or frame.page != "COMBAT_REWARD"
            or not frame.supported_actions[PROCEED]
            or frame.state.vector[4] != 1):
        return None
    v = frame.state.vector
    if v[BELT_START] not in OBSERVED_POTIONS or any(v[BELT_START + 1:BELT_END]):
        return None
    holder = engine._inner.delegate._reward
    if type(holder) is not OrdinaryBelt:
        return None
    if reward_controls(frame, engine).policy_mask is None:
        return None
    visible = tuple(tuple(v[i:i + CHOICE_WIDTH]) for i in range(CHOICES_START, CHOICES_END, CHOICE_WIDTH)
                    if v[i] and v[i] != 6)
    if not visible or len(visible) > MAP_MEMORY_ROWS or any(row[0] not in (1, 3, 4, 15) for row in visible):
        return None
    if any(row[0] == 3 and row[5] != 1 for row in visible):
        return None
    env = engine._source._env
    physical = tuple(kernel().inventory(env))
    if not physical:
        return None
    return PendingReward(env, physical, holder, visible)


def install(engine):
    if hasattr(engine, "_ordinary_map_reward"):
        return engine
    original_step = engine.step
    engine._ordinary_map_reward = None

    def step(action, *, frame_id, action_version):
        with engine._lock:
            frame = engine._current
            pending = engine._ordinary_map_reward
            valid = isinstance(action, Integral) and not isinstance(action, bool)
            if valid and action == RETURN and pending and frame and frame.state.vector[6] == 5:
                if frame.frame_id != frame_id or engine._raw is not engine._source._current:
                    raise StaleFrameError("The reward map has changed")
                if (action_version != frame.action_version or not frame.supported_actions[RETURN]
                        or pending.env is not engine._source._env):
                    raise InterfaceMismatch("No return to this reward from the current map")
                return reopen(engine, frame, pending)

            opening = pending_on_leave(engine, frame) if valid and action == PROCEED else None
            discarding = valid and action == DISCARD_FIRST and pending and frame and frame.state.vector[6] == 5
            fresh = original_step(action, frame_id=frame_id, action_version=action_version)
            engine._ordinary_map_reward = None
            if discarding:
                require(fresh.state.vector[6] == 5 and not any(fresh.state.vector[BELT_START:BELT_END])
                        and frame.state.vector[:6] == fresh.state.vector[:6],
                        "Discarding the original map potion changed the room or player assets")
            remembered = pending if discarding else opening
            if remembered and fresh.state.vector[6] == 5:
                require(tuple(kernel().inventory(remembered.env)) == remembered.inventory,
                        "The map operation changed unclaimed ordinary rewards")
                engine._ordinary_map_reward = remembered
                fresh = buttons(fresh, (RETURN,), ())
                engine._current = fresh
            return fresh

    engine.step = step
    return engine


def reopen(engine, frame, pending):
    setup = engine._inner.delegate
    core = engine._inner._core
    prior = engine._raw.raw_base
    kernel().reopen(pending.env, frame.engine_steps, pending.inventory)
    raw = engine._source._capture()
    require(raw.raw_base[:6] == prior[:6] and raw.raw_base[10:26] == prior[10:26]
            and raw.raw_base[32:112] == prior[32:112] and raw.raw_base[706:898] == prior[706:898],
            "Returning from the map changed character assets")
    core._current = getattr(core, "project_captured", _model_frame)(raw)
    holder = pending.holder
    ui = holder.reward.reward
    require(not ui._open, "Only the reward overview can return from the map")
    ui._packet = ui._provider.peek()
    ui._epoch += 1
    holder.epoch = uuid4().hex
    ui._publish()
    ui._active = True
    setup._reward = holder
    engine._ordinary_map_reward = None
    restored = engine._inner._sync(setup._capture(core._current))
    engine._sync(engine._publish_inner(restored), None)
    out = engine._current
    require(out.page == "COMBAT_REWARD" and out.engine_steps == frame.engine_steps + 1,
            "Ordinary reward return did not settle once")
    return out


def wrap(parent):
    def make_engine(**kwargs):
        return install(parent.make_engine(**kwargs))

    class Public(Session):
        def reset(self, *args, **kwargs):
            with self._lock:
                self.engine._ordinary_map_reward = None
                return super().reset(*args, **kwargs)

        def reset_fixture(self, *args, **kwargs):
            with self._lock:
                self.engine._ordinary_map_reward = None
                return super().reset_fixture(*args, **kwargs)

        def project(self, frame):
            v = frame.state.vector
            pending = self.engine._ordinary_map_reward
            if pending:
                require(v[6] == 5 and frame.supported_actions[RETURN]
                        and not any(v[MAP_MEMORY_START:CHOICES_END]), "No free map reward memory")
                memory = tuple(item for row in pending.visible_rows for item in (*row[:4], 1, 0))
                cells = v[MAP_MEMORY_START:CHOICES_END]
                v = v[:MAP_MEMORY_START] + memory + cells[len(memory):] + v[CHOICES_END:]
            return replace(frame, state=replace(frame.state, vector=v, state_version=frame.state.state_version + TAG))

    def make_session(engine=None):
        e = make_engine() if engine is None else install(engine)
        return Public(parent.make_session(e), e)

    @lru_cache(maxsize=1)
    def signature():
        return version(parent.interface_signature(), make_session, TAG, FILES)

    def has_reward_memory(frame):
        v = frame.state.vector
        return v[6] == 5 and v[MAP_MEMORY_START] in (3, 4, 15)

    def strip(frame):
        v = frame.state.vector
        if has_reward_memory(frame):
            v = v[:MAP_MEMORY_START] + (0,) * (CHOICES_END - MAP_MEMORY_START) + v[CHOICES_END:]
            frame = buttons(frame, (), (RETURN,))
        return replace(frame, state=replace(frame.state, vector=v, state_version=frame.state.state_version.removesuffix(TAG)))

    def transition(before, action, after):
        if action == DISCARD_FIRST and has_reward_memory(before):
            a, b = before.state.vector, after.state.vector
            issues = parent.checks.audit_transition(strip(before), action, strip(after))
            if (not has_reward_memory(after) or not after.supported_actions[RETURN]
                    or a[MAP_MEMORY_START:CHOICES_END] != b[MAP_MEMORY_START:CHOICES_END]):
                issues.append(dict(kind="map_potion_discard_changed_pending_reward"))
            return issues
        if action != RETURN or not has_reward_memory(before):
            return parent.checks.audit_transition(strip(before), action, strip(after))
        a, b = before.state.vector, after.state.vector
        expected = [a[i:i + 4] for i in range(MAP_MEMORY_START, CHOICES_END, CHOICE_WIDTH) if a[i]]
        actual = [b[i:i + 4] for i in range(CHOICES_START, CHOICES_END, CHOICE_WIDTH) if b[i] and b[i] != 6]
        issues = parent.checks.audit_frame(strip(after))
        if (not before.supported_actions[RETURN] or not after.supported_actions[PROCEED]
                or after.page != "COMBAT_REWARD" or a[:6] != b[:6] or a[16:26] != b[16:26]
                or a[32:112] != b[32:112] or a[706:898] != b[706:898] or expected != actual):
            issues.append(dict(kind="ordinary_reward_map_return_changed_inventory", expected=expected, actual=actual))
        return issues

    checks = SimpleNamespace(audit_frame=lambda frame: parent.checks.audit_frame(strip(frame)),
                             audit_transition=transition)
    return SimpleNamespace(__name__=__name__, __file__=__file__, make_engine=make_engine, make_session=make_session,
                           interface_signature=signature, checks=checks)
