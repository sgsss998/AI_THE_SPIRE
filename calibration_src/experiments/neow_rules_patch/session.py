"""Opt-in replacement for one Env.step at a verified clean Silent A20 Neow opening."""
from numbers import Integral
from pathlib import Path
from threading import RLock

from experiments.policy_composed import ComposedPolicySession
from experiments.policy_event_integration.session import load_extension
from experiments.public_shop.session import RING, ShopPolicySession, _ShopCore, _ShopSource
from silent_env.runtime import StaleFrameError, UnverifiedSemanticsError

HERE=Path(__file__).resolve().parent
MANIFEST=HERE/'build/4accc6c1-b4e9-4109-8e4d-ad78150e8fb5/BUILD.json'
BUILD='7bd185352cf1a4e595522508e5332d7d6461a6aed1e9b2f398c96da17862b2d4'


class _NeowRulesSource(_ShopSource):
    """Normal play shares the stable backend; only the starting transaction calls the new linked kernel."""
    def __init__(self):
        super().__init__()
        self.neow_module = load_extension(MANIFEST,BUILD)

    def verified_opening(self):
        frame = self._current
        return (frame is not None and self._env is not None and self._env.steps==frame.engine_steps==0
                and frame.raw_base[:10]==(59,66,99,0,1,20,1,0,10,6)
                and frame.raw_base[16:24]==(2,0,0,0,0,0,13,1) and frame.raw_base[32]==RING+1
                and self.neow_module.opening(self._env))

    def step(self, policy_id, *, frame_id):
        with self._lock:
            if not self.verified_opening():
                return super().step(policy_id,frame_id=frame_id)
            frame = self._current
            if type(frame_id) is not str or frame.frame_id!=frame_id:
                raise StaleFrameError("Expected the current unconsumed Neow frame")
            if isinstance(policy_id,bool) or not isinstance(policy_id,Integral):
                raise ValueError("Expected an integer A189 decision")
            b = next((b for b in frame.bindings if b.policy_id==policy_id),None)
            if (b is None or b.operation!="choose_event_option" or b.simulator_id!=81+b.choice_row
                    or not 0<=b.choice_row<4 or not frame.backend_mask[b.simulator_id]
                    or frame.raw_base[323+6*b.choice_row]==17 or not self._env.is_valid(b.simulator_id)):
                raise UnverifiedSemanticsError("Illegal or unverified Neow choice")
            self.previous_origin = "neow"
            self._current = None
            try:
                if not self.neow_module.step(self._env,b.simulator_id) or self._env.steps!=1:
                    raise RuntimeError("Neow rules did not consume exactly one step")
                return self._capture()
            finally:
                self.previous_origin = None


class VerifiedNeowOpening:
    def has_verified_neow_hp_rules(self,frame_id):
        with self._lock:
            frame = self._current
            source = self._core._session
            current = bool(frame is not None and isinstance(frame_id,str) and frame.frame_id==frame_id
                        and self._parent is self.delegate._current and self._parent is not None
                        and frame.page=="DELEGATED" and isinstance(source,_NeowRulesSource)
                        and source.verified_opening())
            if current:
                self.delegate._provider.peek()
            return current


class _RulesCore(_ShopCore):
    def __init__(self):
        self._session=_NeowRulesSource()
        self._current=None
        self._lock=RLock()


class NeowRulesShopSession(VerifiedNeowOpening,ShopPolicySession):
    def __init__(self):
        self._core=_RulesCore()
        self.delegate=ComposedPolicySession(delegate=self._core)
        self._lock=RLock()
        self._current=self._parent=self._page=None
        self._result_action=None
        self._shop_reset()
