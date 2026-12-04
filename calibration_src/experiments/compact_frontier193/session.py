"""Use the potion and direct-relic pages on one A193 game, with a dedicated observation version."""
from dataclasses import replace
from threading import RLock
from uuid import uuid4

from experiments.action193_grid import CompactPolicySession as BaseSession
from experiments.neow_direct_frontier193 import wrap as direct_results
from experiments.public_hand_fees.session import SUFFIX
from experiments.reward_frontier193.session import CompactPolicySession as PotionPages
from experiments.runtime_death_boundary.session import SettledSession
from silent_env.action193 import POLICY_VERSION
from silent_env.interface import InterfaceMismatch
from silent_env.runtime import StaleFrameError


class CompactPolicySession:
    def __init__(self, backing=None, *, require_settlement=True):
        if type(require_settlement) is not bool:
            raise ValueError("An explicit boolean is required for the death observation rule")
        self.backing = BaseSession() if backing is None else backing
        pages = PotionPages(delegate=direct_results(self.backing))
        self.pages = SettledSession(delegate=pages, backing=self.backing) if require_settlement else pages
        self._frame = self._bound = None
        self._lock = RLock()

    def _publish(self, frame):
        version = frame.state.state_version
        if not version.endswith(SUFFIX) or frame.action_version != POLICY_VERSION or frame.training_eligible:
            raise InterfaceMismatch("Unexpected model contract")
        version = version.removesuffix(SUFFIX) + "+neow-direct-results-v1" + SUFFIX
        self._bound = frame
        self._frame = replace(frame, frame_id=str(uuid4()), state=replace(frame.state, state_version=version))
        return self._frame

    def reset(self, seed, *, ascension=20, final_act=True):
        with self._lock:
            self._frame = self._bound = None
            return self._publish(self.pages.reset(seed, ascension=ascension, final_act=final_act))

    def reset_fixture(self, request):
        with self._lock:
            self._frame = self._bound = None
            return self._publish(self.pages.reset_fixture(request))

    def step(self, action_id, *, frame_id, action_version):
        with self._lock:
            if self._frame is None or self._frame.frame_id != frame_id:
                raise StaleFrameError("Expected the latest combined decision")
            if action_version != POLICY_VERSION:
                raise InterfaceMismatch("Expected current A193 coordinates")
            next_frame = self.pages.step(action_id, frame_id=self._bound.frame_id, action_version=action_version)
            return self._publish(next_frame)
