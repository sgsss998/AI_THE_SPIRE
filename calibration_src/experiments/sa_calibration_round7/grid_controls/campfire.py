"""Return from a standard Smith grid to the campfire before committing any upgrade."""
from dataclasses import replace
from experiments.hand_binding_v3.model_env import _model_frame
from experiments.policy_neow_cards.session import require
from experiments.wing_removal_640.session import current_deck
from silent_env.runtime import StaleFrameError
from silent_env.interface import InterfaceMismatch
from ..grids.session import PREFIX, origin
from ..smith.session import rule


class CampfireMixin:
    def _r7_grid_list(self,p):
        f=super()._r7_grid_list(p)
        if (f.page!=PREFIX+"GRID" or p.label!="REST" or p.selected is not None or any(f.state.vector[17:22])
                or getattr(self,"_r7_fire_snapshot",None) is None or self._r7_fire_offer is not p.offer
                or p.raw is not self._raw or len(p.selectable)!=len(p.positions)):
            return f
        mask=tuple(x or i==173 for i,x in enumerate(f.supported_actions))
        self._current=replace(f,supported_actions=mask,policy_mask=mask,action_gaps=())
        return self._current

    def step(self,action_id,*,frame_id,action_version):
        with self._lock:
            f=self._current
            p=getattr(self,"_r7_picker",None)
            if (f is not None and f.page==PREFIX+"GRID" and p and getattr(self,"_r7_fire_offer",None) is p.offer
                    and action_id==173 and p.selected is None and f.supported_actions[173]):
                if frame_id!=f.frame_id or self._raw is not p.raw or self._source._current is not p.raw:
                    raise StaleFrameError("The campfire selection has expired")
                if action_version!=f.action_version:
                    raise InterfaceMismatch("Unexpected campfire action version")
                require(current_deck(self)==p.cards and self._source._env.steps==p.raw.engine_steps,"The campfire changed")
                rule().return_to_fire(self._source._env,self._r7_fire_snapshot)
                raw=self._source._capture()
                inner=self._inner
                inner._core._current=_model_frame(raw)
                restored=inner._sync(inner.delegate._capture(inner._core._current))
                self._sync(self._publish_inner(restored),None)
                out=self._current
                require(out.page==p.offer.page and out.state.vector[:898]==p.offer.state.vector[:898]
                        and out.supported_actions==p.offer.supported_actions and current_deck(self)==p.cards,
                        "Cancel changed the available campfire options or player resources")
                self._r7_picker=self._r7_fire_offer=self._r7_fire_snapshot=None
                return out
            if f is not None and f.page=="DELEGATED" and not any(f.state.vector[17:22]) and action_id==111:
                if origin(f,self._raw,action_id)==(3,"REST"):
                    self._r7_fire_offer=f
                    self._r7_fire_snapshot=self._source._env.clone()
            return super().step(action_id,frame_id=frame_id,action_version=action_version)
