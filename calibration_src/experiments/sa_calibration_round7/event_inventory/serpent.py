"""Keep the serpent dialogue open when dropping a carried combat-only potion."""
from dataclasses import replace
from numbers import Integral
from experiments.reward_mask_parity193.session import OUTSIDE, POTION_IDS
from experiments.sa_calibration_round4.events.serpent import CONTINUE, LEAVE
from silent_env.interface import InterfaceMismatch
from silent_env.runtime import StaleFrameError
from ..snake_belt.session import Belt

class EventBelt(Belt):
    def _event_page(self, page):
        frame=super()._event_page(page)
        base=self._underlying
        v=frame.state.vector
        slots=int(v[16])
        if (page not in (CONTINUE,LEAVE) or base.page!="DELEGATED" or not 1<=slots<=5
                or not any(v[17:17+slots]) or any(v[17+slots:22]) or base.state.vector[17:22]!=v[17:22]
                or base.state.vector[6]!=(1 if page==CONTINUE else 5) or v[2969]!=(1 if page==CONTINUE else 2)):
            return frame
        allowed={110}
        for slot,item in enumerate(v[17:17+slots]):
            if not item:
                continue
            if item not in POTION_IDS-OUTSIDE or not base.supported_actions[105+slot]:
                return frame
            allowed.add(105+slot)
        mask=tuple(i in allowed for i in range(len(frame.supported_actions)))
        self._visible=replace(frame,supported_actions=mask,policy_mask=mask,action_gaps=())
        return self._visible

    def step(self,action,*,frame_id,action_version):
        with self._lock:
            frame=self._visible
            if (frame is None or frame.page not in (CONTINUE,LEAVE) or isinstance(action,bool)
                    or not isinstance(action,Integral) or not 105<=action<110 or not frame.supported_actions[action]):
                return super().step(action,frame_id=frame_id,action_version=action_version)
            if frame.frame_id!=frame_id:
                raise StaleFrameError("Serpent dialogue or carried potion changed")
            if frame.action_version!=action_version:
                raise InterfaceMismatch("Unexpected serpent action version")
            before=self._underlying
            after=self._submit(action)
            slot=17+action-105
            v,w=before.state.vector,after.state.vector
            if (after.engine_steps!=before.engine_steps+1 or after.page!=before.page or not v[slot] or w[slot]
                    or v[:slot]!=w[:slot] or v[slot+1:322]!=w[slot+1:322] or v[322:898]!=w[322:898]
                    or v[2586:2683]!=w[2586:2683]):
                raise InterfaceMismatch("Discard changed a different potion, player resource, card or route")
            return self._event_page(frame.page)


def attach(owner):
    node=owner
    while node is not None:
        for key in ("delegate","base","owner"):
            child=vars(node).get(key)
            if type(child) is Belt:
                if child._visible is not None:
                    raise InterfaceMismatch("Install before opening the game")
                setattr(node,key,EventBelt(child.engine,child.delegate))
                return owner
        node=next((vars(node)[k] for k in ("delegate","base","owner") if k in vars(node)),None)
    raise InterfaceMismatch("The standard serpent wrapper is missing")
