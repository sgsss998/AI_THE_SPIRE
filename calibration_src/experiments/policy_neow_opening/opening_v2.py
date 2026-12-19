"""Preserve the native Leave decision when the Neow reward resolves directly."""
from dataclasses import replace
from uuid import uuid4

from silent_env.interface import InterfaceMismatch
from silent_env.runtime import StaleFrameError, UnverifiedSemanticsError
from .session import COUNT, END, REFS, START, VALUES, NeowPolicySession as OpeningV1
from silent_env.policy_actions import POLICY_VERSION
from numbers import Integral

VERSION = "silent-grid-neow-opening-v2"


class NeowPolicySession(OpeningV1):
    def _version(self, frame):
        self._current = replace(frame, state=replace(frame.state, state_version=VERSION))
        return self._current

    def reset(self, seed, *, ascension=20, final_act=True):
        with self._lock:
            return self._version(super().reset(seed, ascension=ascension, final_act=final_act))

    def reset_fixture(self, request):
        with self._lock:
            return self._version(super().reset_fixture(request))

    def _direct_result(self, prior, source, aid):
        offset = START + 6 * (aid - 110)
        bonus, cost = prior.state.vector[offset + 1:offset + 3]
        # Three opening trajectories retained the old deck until after Leave.
        # Other direct effect timings are not established by those trajectories.
        verified = (bonus, cost) == (2, 2)
        if verified:
            bits = list(prior.state.vector)
            bits[START:END] = [8, 0, 0, 0, 0, 1] + [0] * (END - START - 6)
            bits[COUNT] = 1
            bits[REFS:REFS + 65] = [2] + [0] * 64
            bits[VALUES:VALUES + 146] = [2, 1] + [0] * 144
        else:
            # Quarantined diagnostic sentinel cannot feed a decision or rollout.
            bits = [0] * len(prior.state.vector)
        self._current = replace(source, frame_id=str(uuid4()),
            state=replace(source.state, vector=tuple(bits), state_version=VERSION),
            page="NEOW_RESULT" if verified else "NEOW_RESULT_UNVERIFIED",
            policy_mask=None, supported_actions=tuple(verified and i == 110 for i in range(189)),
            action_gaps=("native_neow_optional_controls_not_certified",) if verified
                        else ("native_neow_direct_effect_timing_unverified",))
        return self._current

    def step(self, action_id, *, frame_id, action_version):
        with self._lock:
            prior = self._current
            if prior is not None and prior.page == "NEOW_RESULT":
                if frame_id != prior.frame_id or self._source is not self._delegate._current:
                    raise StaleFrameError("Current Neow result and underlying map required")
                if type(action_version) is not str or action_version != POLICY_VERSION:
                    raise InterfaceMismatch("Wrong A189 version")
                if isinstance(action_id, bool) or not isinstance(action_id, Integral) or action_id != 110:
                    raise UnverifiedSemanticsError("Only the result page's Leave is supported")
                return self._version(self._publish(self._source))
            after = super().step(action_id, frame_id=frame_id, action_version=action_version)
            if (prior.page == "NEOW_OFFERS" and after.page == "DELEGATED"
                    and after.state.vector[6] == 5 and not after.done):
                return self._direct_result(prior, after, action_id)
            return self._version(after)
