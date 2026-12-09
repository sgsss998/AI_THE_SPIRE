"""Publish the original ceremony for an ordinary Wheel of Change Decay prize."""

from dataclasses import replace
from functools import lru_cache
from numbers import Integral
from types import SimpleNamespace
from uuid import uuid4

from experiments.policy_neow_cards.session import require
from silent_env.interface import InterfaceMismatch
from silent_env.observation import schema
from silent_env.runtime import StaleFrameError, UnverifiedSemanticsError

from ...bonfire_offerings import Session
from ...opening_inventory import version
from ...ordinary_pairs.reward_inventory.map_return import ordinary_edition as parent
from ..registered_rewards_and_guardian.composition import compose
from ..registered_wheel_damage_timing import session as timing


TAG = "+r7-original-wheel-decay-prize-v1"
FILE = "development_pairs/registered_wheel_curse_1207/edition.py"
PAGES = ("WHEEL_DECAY_PLAY", "WHEEL_DECAY_SPIN", "WHEEL_DECAY_PRIZE", "WHEEL_DECAY_LEAVE")
CURSE = schema()["enums"]["CardId"]["DECAY"] + 1
CURSE_QUOTE = 256
PHASE = timing.wheel.probe
WHEEL = timing.wheel.wheel


def eligible(engine, frame):
    if (frame.done or frame.page != "DELEGATED" or engine._raw is not engine._source._current
            or engine._raw.engine_steps != frame.engine_steps):
        return False
    v = frame.state.vector
    if (v[4:10] != (1, 20, 1, 0, 3, WHEEL.WHEEL) or v[322:328] != (8, 0, 0, 0, 0, 1)
            or v[16:22] != (2, 0, 0, 0, 0, 0) or set(dict(timing.relics(v))) != {timing.RING}
            or not 0 < v[22] < 96 or {i for i, on in enumerate(frame.supported_actions) if on} != {110}
            or not any((b.policy_id, b.simulator_id, b.operation) == (110, 81, "choose_event_option")
                       for b in engine._raw.bindings)):
        return False
    return (tuple(PHASE().phase(engine._source._env)) == (0, -1)
            and timing.wheel.Sequence(timing.words(engine)).integer(6) == 3)


def shown(frame, origin, stage):
    base = WHEEL.leave(frame, origin) if stage == 3 else frame
    v = list(base.state.vector)
    v[2968:3114] = [2, stage] + [0] * 144
    if stage == 2:
        v[2970], v[2978] = CURSE_QUOTE, CURSE
    mask = tuple(i == 110 for i in range(len(base.supported_actions)))
    return replace(base, page=PAGES[stage], state=replace(base.state, vector=tuple(v)),
                   supported_actions=mask, policy_mask=mask, action_gaps=())


def wrap(base):
    class Public(Session):
        def mark(self, frame):
            visible = shown(frame, self._origin, self._stage) if self._stage >= 0 else frame
            self._shown = replace(visible, frame_id=str(uuid4()) if self._stage >= 0 else visible.frame_id,
                                  state=replace(visible.state, state_version=visible.state.state_version + TAG))
            return self._shown

        def project(self, frame):
            self._under = frame
            self._stage = 0 if eligible(self.engine, frame) else -1
            self._origin = frame if self._stage == 0 else None
            return self.mark(frame)

        def step(self, action, *, frame_id, action_version, **kwargs):
            with self._lock:
                if getattr(self, "_stage", -1) < 0:
                    return super().step(action, frame_id=frame_id, action_version=action_version, **kwargs)
                if frame_id != self._shown.frame_id:
                    raise StaleFrameError("The Wheel decision has changed")
                if action_version != self._shown.action_version:
                    raise InterfaceMismatch("The Wheel uses a different interface")
                if isinstance(action, bool) or not isinstance(action, Integral) or action != 110:
                    raise UnverifiedSemanticsError("The Decay Wheel stage has one original option")
                if self._stage == 3:
                    return self.project(self._under)
                if self._stage == 0:
                    self._stage = 1
                    return self.mark(self._under)

                before = self._under.state.vector
                self._under = self.delegate.step(110, frame_id=self._under.frame_id, action_version=action_version, **kwargs)
                after = self._under.state.vector
                require(before[:6] == after[:6] and before[16:22] == after[16:22] and before[32:112] == after[32:112],
                        "The Decay prize changed resources other than the deck")
                if self._stage == 1:
                    require(tuple(PHASE().phase(self.engine._source._env)) == (1, 3)
                            and before[22] == after[22] and before[706:898] == after[706:898],
                            "The Wheel spin did not offer a still-unclaimed curse")
                else:
                    slot = 706 + 2 * int(before[22])
                    require(after[6] == 5 and after[22] == before[22] + 1
                            and after[706:slot] == before[706:slot] and after[slot:slot + 2] == (CURSE, 0)
                            and after[slot + 2:898] == before[slot + 2:898],
                            "The Wheel did not append exactly the visible Decay")
                self._stage += 1
                return self.mark(self._under)

    def make_session(engine=None):
        live = base.make_engine() if engine is None else engine
        return Public(base.make_session(live), live)

    @lru_cache(maxsize=1)
    def signature():
        return version(base.interface_signature(), make_session, TAG, (FILE,))

    def strip(frame):
        return replace(frame, state=replace(frame.state, state_version=frame.state.state_version.removesuffix(TAG)))

    def audit_frame(frame):
        if frame.page not in PAGES:
            return base.checks.audit_frame(strip(frame))
        stage = PAGES.index(frame.page)
        v = frame.state.vector
        quote = (CURSE_QUOTE, CURSE) if stage == 2 else (0, 0)
        if (v[2968:2970] == (2, stage) and (v[2970], v[2978]) == quote
                and frame.policy_mask == frame.supported_actions
                and {i for i, on in enumerate(frame.supported_actions) if on} == {110}):
            return []
        return [dict(kind="wheel_decay_inconsistent_visible_stage")]

    def audit_transition(before, action, after):
        if before.page not in PAGES:
            return audit_frame(after) if after.page == PAGES[0] else base.checks.audit_transition(strip(before), action, strip(after))
        stage = PAGES.index(before.page)
        expected = PAGES[stage + 1] if stage < 3 else "DELEGATED"
        if action != 110 or after.page != expected:
            return [dict(kind="wheel_decay_unexpected_transition", stage=stage, action=action)]
        return audit_frame(after)

    return SimpleNamespace(__name__=__name__, __file__=__file__, make_engine=base.make_engine,
                           make_session=make_session, interface_signature=signature,
                           checks=SimpleNamespace(audit_frame=audit_frame, audit_transition=audit_transition))


runtime, geometry, SilentA20 = compose(parent, (wrap,))
make_engine, make_session = runtime.make_engine, runtime.make_session
interface_signature, checks = runtime.interface_signature, runtime.checks
