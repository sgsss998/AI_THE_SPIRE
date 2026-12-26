"""Return from the map to the same visited merchant and unchanged shelf."""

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


TAG = "+r7-visited-merchant-map-return-v1"
END, RETURN, PROCEED = 706, 176, 171
ROW_WIDTH, STOCK_CAPACITY = 6, 14
START = END - (STOCK_CAPACITY + 1) * ROW_WIDTH
MERCHANT_MEMORY = (15, 0, 0, 0, 1, 0)
FILES = ("shop_door/map_return.py", "shop_door/map_return.cpp")


@dataclass(frozen=True)
class VisitedMerchant:
    environment: object
    stock: tuple
    shelf: tuple
    location: tuple


@lru_cache(maxsize=1)
def native():
    with TemporaryDirectory() as folder:
        return build(folder, Path(__file__).with_suffix(".cpp"), "_r7_shop_room_map")


def merchant_at_door(engine, frame):
    if (frame is None or frame.page != "SHOP_ROOM" or not frame.supported_actions[PROCEED]
            or engine._raw is not engine._source._current or engine._inner.shop_page != "SHOP_ROOM"):
        return None
    v = frame.state.vector
    if v[4:10] != (1, 20, 8, 0, 1, 0):
        return None
    shelf = tuple(engine._inner._remembered)
    if not 0 < len(shelf) <= STOCK_CAPACITY or any(len(row) != ROW_WIDTH or row[0] not in (1, 2, 3, 11) for row in shelf):
        return None
    environment = engine._source._env
    stock = tuple(native().stock(environment))
    if not stock:
        return None
    return VisitedMerchant(environment, stock, shelf, v[3:6])


def reopen(engine, frame, pending):
    shop = engine._inner
    core = shop._core
    prior = engine._raw.raw_base
    native().reopen(pending.environment, frame.engine_steps, pending.stock)
    raw = engine._source._capture()
    require(raw.raw_base[:6] == prior[:6] and raw.raw_base[10:26] == prior[10:26]
            and raw.raw_base[32:112] == prior[32:112] and raw.raw_base[706:898] == prior[706:898],
            "Returning to the merchant changed character assets")
    core._current = getattr(core, "project_captured", _model_frame)(raw)
    shop._sync(shop.delegate._capture(core._current))
    shop._remembered = pending.shelf
    engine._merchant_overlook = None
    engine._sync(engine._publish_inner(shop._door()), None)
    out = engine._current
    require(out.page == "SHOP_ROOM" and out.engine_steps == frame.engine_steps + 1,
            "The merchant door did not reopen once")
    return out


def install(engine):
    if hasattr(engine, "_merchant_overlook"):
        return engine
    original_step = engine.step
    engine._merchant_overlook = None

    def step(action, *, frame_id, action_version):
        with engine._lock:
            frame = engine._current
            pending = engine._merchant_overlook
            valid = isinstance(action, Integral) and not isinstance(action, bool)
            if valid and action == RETURN and pending and frame and frame.state.vector[6] == 5:
                if frame.frame_id != frame_id or engine._raw is not engine._source._current:
                    raise StaleFrameError("The merchant map has changed")
                if (action_version != frame.action_version or not frame.supported_actions[RETURN]
                        or pending.environment is not engine._source._env):
                    raise InterfaceMismatch("The current map cannot return to that merchant")
                return reopen(engine, frame, pending)

            leaving = merchant_at_door(engine, frame) if valid and action == PROCEED else None
            fresh = original_step(action, frame_id=frame_id, action_version=action_version)
            remembered = leaving or pending
            engine._merchant_overlook = None
            if remembered and fresh.state.vector[6] == 5 and fresh.state.vector[3:6] == remembered.location:
                require(tuple(native().stock(remembered.environment)) == remembered.stock,
                        "The map operation changed merchandise")
                engine._merchant_overlook = remembered
                fresh = buttons(fresh, (RETURN,), ())
                engine._current = fresh
            return fresh

    engine.step = step
    return engine


def wrap(base):
    def make_engine(**kwargs):
        return install(base.make_engine(**kwargs))

    class Public(Session):
        def reset(self, *args, **kwargs):
            with self._lock:
                self.engine._merchant_overlook = None
                return super().reset(*args, **kwargs)

        def reset_fixture(self, *args, **kwargs):
            with self._lock:
                self.engine._merchant_overlook = None
                return super().reset_fixture(*args, **kwargs)

        def project(self, frame):
            pending = self.engine._merchant_overlook
            v = frame.state.vector
            if pending:
                require(v[6] == 5 and frame.supported_actions[RETURN] and not any(v[START:END]),
                        "Merchant map memory overlaps other map options")
                shelf = tuple(value for row in pending.shelf for value in (*row[:4], 1, 0))
                memory = MERCHANT_MEMORY + shelf
                v = v[:START] + memory + v[START + len(memory):]
            return replace(frame, state=replace(frame.state, vector=v, state_version=frame.state.state_version + TAG))

    def make_session(engine=None):
        live = make_engine() if engine is None else install(engine)
        return Public(base.make_session(live), live)

    @lru_cache(maxsize=1)
    def signature():
        return version(base.interface_signature(), make_session, TAG, FILES)

    def has_memory(frame):
        v = frame.state.vector
        return v[6] == 5 and v[START:START + ROW_WIDTH] == MERCHANT_MEMORY

    def strip(frame):
        v = frame.state.vector
        if has_memory(frame):
            v = v[:START] + (0,) * (END - START) + v[END:]
            # The engine already published Return to the inner audit frames.
            # Strip only the outer state addition so their action masks agree.
        return replace(frame, state=replace(frame.state, vector=v, state_version=frame.state.state_version.removesuffix(TAG)))

    def transition(before, action, after):
        if action != RETURN or not has_memory(before):
            return base.checks.audit_transition(strip(before), action, strip(after))
        a, b = before.state.vector, after.state.vector
        expected = [a[i:i + 4] for i in range(START + ROW_WIDTH, END, ROW_WIDTH) if a[i]]
        actual = [b[i:i + 4] for i in range(322, END, ROW_WIDTH) if b[i + 4] == 1 and b[i]]
        issues = base.checks.audit_frame(strip(after))
        if (after.page != "SHOP_ROOM" or not before.supported_actions[RETURN]
                or a[:6] != b[:6] or a[16:24] != b[16:24] or a[32:112] != b[32:112]
                or a[706:898] != b[706:898] or expected != actual):
            issues.append(dict(kind="map_merchant_return_changed_assets_or_shelf", expected=expected, actual=actual))
        return issues

    checks = SimpleNamespace(audit_frame=lambda frame: base.checks.audit_frame(strip(frame)),
                             audit_transition=transition)
    return SimpleNamespace(__name__=__name__, __file__=__file__, make_engine=make_engine, make_session=make_session,
                           interface_signature=signature, checks=checks)
