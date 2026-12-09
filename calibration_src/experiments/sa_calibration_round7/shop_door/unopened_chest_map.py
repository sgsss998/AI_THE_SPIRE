"""Let the player revisit the same unopened chest from its room map."""

from dataclasses import dataclass, replace
from functools import lru_cache
from numbers import Integral
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace

from experiments.hand_binding_v3.model_env import _model_frame
from experiments.reward_ui_adapter.adapter import require
from silent_env.interface import InterfaceMismatch
from silent_env.runtime import StaleFrameError

from ..bonfire_offerings import Session
from ..death_family.thief_rewards.observation.build import build
from ..opening_inventory import version
from ..ordinary_pairs.reward_inventory.map_return.session import buttons
from . import original_shop

TAG = "+r7-unopened-chest-map-return-v1"
FILES = ("shop_door/unopened_chest_map.py", "shop_door/unopened_chest_map.cpp",
         "shop_door/original_shop.py", "acceptance_wide/gym_env.py")
RETURN, PROCEED = 176, 171
MAP, CHEST, CHEST_SIZE = 5, 6, 30


@dataclass(frozen=True)
class UnopenedChest:
    environment: object
    key: tuple
    location: tuple
    size: int


@lru_cache(maxsize=1)
def native():
    with TemporaryDirectory() as folder:
        return build(folder, Path(__file__).with_suffix(".cpp"), "_r7_unopened_chest_map")


def location(vector):
    return vector[3:6] + vector[10:12]


def assets(vector):
    return vector[:6] + vector[10:26] + vector[32:112] + vector[706:898]


def leaving_chest(engine, frame):
    if (frame is None or frame.state.vector[6] != CHEST or not frame.supported_actions[110]
            or not frame.supported_actions[PROCEED] or engine._raw is not engine._source._current):
        return None
    vector = frame.state.vector
    size = int(vector[CHEST_SIZE])
    if size not in (1, 2, 3) or size != vector[CHEST_SIZE]:
        return None
    environment = engine._source._env
    key = tuple(native().chest_key(environment))
    return UnopenedChest(environment, key, location(vector), size) if key else None


def reopen(engine, frame, pending):
    prior = engine._raw.raw_base
    native().reopen(pending.environment, frame.engine_steps, pending.key)
    raw = engine._source._capture()
    require(assets(prior) == assets(raw.raw_base), "Reopening the chest view changed the player or map position")
    inner = engine._inner
    core = inner._core
    core._current = getattr(core, "project_captured", _model_frame)(raw)
    restored = inner._sync(inner.delegate._capture(core._current))
    engine._unopened_chest_return = None
    engine._sync(engine._publish_inner(restored), None)
    opened = engine._current
    require(opened.state.vector[6] == CHEST and opened.state.vector[CHEST_SIZE] == pending.size
            and opened.engine_steps == frame.engine_steps + 1 and opened.supported_actions[110],
            "The original unopened chest did not return")
    return opened


def install(engine):
    if hasattr(engine, "_unopened_chest_return"):
        return engine
    engine._unopened_chest_return = None
    original_step = engine.step

    def step(action, *, frame_id, action_version):
        with engine._lock:
            frame = engine._current
            pending = engine._unopened_chest_return
            valid = isinstance(action, Integral) and not isinstance(action, bool)
            if valid and action == RETURN and pending and frame and frame.state.vector[6] == MAP:
                if frame.frame_id != frame_id or engine._raw is not engine._source._current:
                    raise StaleFrameError("The chest map frame has changed")
                if (action_version != frame.action_version or not frame.supported_actions[RETURN]
                        or pending.environment is not engine._source._env):
                    raise InterfaceMismatch("The current map cannot return to the remembered chest")
                return reopen(engine, frame, pending)
            leaving = leaving_chest(engine, frame) if valid and action == PROCEED else None
            fresh = original_step(action, frame_id=frame_id, action_version=action_version)
            remembered = leaving or pending
            engine._unopened_chest_return = None
            vector = fresh.state.vector
            if (remembered and vector[6] == MAP and location(vector) == remembered.location
                    and remembered.environment is engine._source._env):
                require(tuple(native().chest_key(remembered.environment)) == remembered.key,
                        "Viewing the map changed the unopened chest or its random streams")
                engine._unopened_chest_return = remembered
                fresh = buttons(fresh, (RETURN,), ())
                engine._current = fresh
            return fresh

    engine.step = step
    return engine


def has_memory(frame):
    return frame.state.vector[6] == MAP and frame.state.vector[CHEST_SIZE] in (1, 2, 3)


def wrap(parent):
    def make_engine(*, original_engine_steps=None, **kwargs):
        engine = install(parent.make_engine(**kwargs))
        if kwargs.get("original_sources") is not None:
            original_shop.install(engine, original_engine_steps)
        return engine

    class Public(Session):
        def reset(self, *args, **kwargs):
            with self._lock:
                self.engine._unopened_chest_return = None
                return super().reset(*args, **kwargs)

        def reset_fixture(self, *args, **kwargs):
            with self._lock:
                self.engine._unopened_chest_return = None
                return super().reset_fixture(*args, **kwargs)

        def project(self, frame):
            pending = self.engine._unopened_chest_return
            vector = frame.state.vector
            if pending:
                require(vector[6] == MAP and not vector[CHEST_SIZE] and frame.supported_actions[RETURN],
                        "The chest size cannot be published on this map")
                vector = vector[:CHEST_SIZE] + (pending.size,) + vector[CHEST_SIZE + 1:]
            return replace(frame, state=replace(frame.state, vector=vector, state_version=frame.state.state_version + TAG))

    def make_session(engine=None):
        live = make_engine() if engine is None else install(engine)
        return Public(parent.make_session(live), live)

    def strip(frame):
        vector = frame.state.vector
        if has_memory(frame):
            vector = vector[:CHEST_SIZE] + (0,) + vector[CHEST_SIZE + 1:]
            # Keep the engine action mask shared by the underlying audit frames.
        return replace(frame, state=replace(frame.state, vector=vector,
                                            state_version=frame.state.state_version.removesuffix(TAG)))

    def transition(before, action, after):
        if action != RETURN or not has_memory(before):
            return parent.checks.audit_transition(strip(before), action, strip(after))
        a, b = before.state.vector, after.state.vector
        issues = parent.checks.audit_frame(strip(after))
        if (b[6] != CHEST or a[CHEST_SIZE] != b[CHEST_SIZE] or assets(a) != assets(b)
                or not before.supported_actions[RETURN] or not after.supported_actions[110]
                or after.engine_steps != before.engine_steps + 1):
            issues.append({"kind": "chest_map_return_changed_the_chest_or_assets"})
        return issues

    @lru_cache(maxsize=1)
    def signature():
        return version(parent.interface_signature(), make_session, TAG, FILES)

    checks = SimpleNamespace(audit_frame=lambda frame: parent.checks.audit_frame(strip(frame)),
                             audit_transition=transition)
    return SimpleNamespace(__name__=__name__, __file__=__file__, make_engine=make_engine, make_session=make_session,
                           interface_signature=signature, checks=checks)
