"""One opt-in environment for Neow, Setup, shop, grid, rewards, events and public memory."""
from dataclasses import replace
from threading import RLock

from experiments.policy_neow_opening import NeowPolicySession
from experiments.neow_rules_patch.session import _NeowRulesSource, VerifiedNeowOpening
from experiments.public_shop.session import ShopPolicySession, _ShopSource
from .session import SetupPolicySession, _Core, _Source

LEGACY_VERSION = "silent-compact-neow-result-shop-grid-setup-legacy-v3"
VERSION = "silent-compact-neow-result-shop-grid-setup-v3"


class _CombinedSource(_Source,_ShopSource):
    """The combat selection, shop, permanent grid and event providers share one Env."""

class _CorrectedSource(_Source,_NeowRulesSource):
    """Only the checked Neow opening transaction changes compared with the old kernel."""


class _Inner(VerifiedNeowOpening,ShopPolicySession):
    def __init__(self,source_class):
        self._core = _Core(source_class)
        self.delegate = SetupPolicySession(core=self._core)
        self._lock = RLock()
        self._current = self._parent = self._page = None
        self._result_action = None
        self._shop_reset()


class CompactPolicySession(NeowPolicySession):
    """A clean A20 opening uses the validated kernel patch. Legacy mode retains its action limits."""
    def __init__(self, *, legacy_neow=False):
        if type(legacy_neow) is not bool:
            raise ValueError("Expected explicit boolean legacy_neow")
        self._version_name = LEGACY_VERSION if legacy_neow else VERSION
        super().__init__(delegate=_Inner(_CombinedSource if legacy_neow else _CorrectedSource))

    def _version(self,frame):
        self._current = replace(frame,state=replace(frame.state,state_version=self._version_name))
        return self._current

    def reset(self,seed,*,ascension=20,final_act=True):
        with self._lock:
            return self._version(super().reset(seed,ascension=ascension,final_act=final_act))

    def reset_fixture(self,request):
        with self._lock:
            return self._version(super().reset_fixture(request))

    def step(self,action_id,*,frame_id,action_version):
        with self._lock:
            return self._version(super().step(action_id,frame_id=frame_id,action_version=action_version))
