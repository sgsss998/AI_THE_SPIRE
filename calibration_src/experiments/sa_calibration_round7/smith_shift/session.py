"""Bind Smith to its displayed index when Coffee Dripper disables the preceding Rest option."""
from dataclasses import replace
from numbers import Integral

from experiments.common_relic193.rules import relic_id
from experiments.hand_binding_v3.model_env import _model_frame
from experiments.permanent_grid193.session import bound
from experiments.policy_neow_cards.session import require
from experiments.wing_removal_640.session import current_deck
from silent_env.action193 import POLICY_VERSION
from silent_env.interface import InterfaceMismatch
from silent_env.runtime import StaleFrameError
from ..grids.session import Picker,PREFIX,positions
from ..smith.session import rule

COFFEE=relic_id('COFFEE_DRIPPER')


def quoted(engine,f,raw,action):
    if action!=110 or not f or f.page!='DELEGATED' or f.done or not bound(raw) or raw is not engine._source._current:
        return False
    v=f.state.vector
    return (v[5:9]==(20,7,0,2) and COFFEE in v[32:112:2] and v[322:334]==(0,)*6+(10,1,0,0,0,1)
            and f.supported_actions[action] and not raw.backend_mask[81] and raw.backend_mask[82]
            and any((b.policy_id,b.simulator_id,b.choice_row,b.operation)==(action,82,1,'choose_rest_option') for b in raw.bindings)
            and f.engine_steps==raw.engine_steps==engine._source._env.steps)


class ShiftedSmithMixin:
    def _r7_grid_list(self,p):
        f=super()._r7_grid_list(p)
        if p is not getattr(self,'_shifted_grid',None) or p.selected is not None:return f
        buttons=list(f.supported_actions);buttons[173]=True;buttons=tuple(buttons)
        empty=not any(f.state.vector[17:22])
        self._current=replace(f,supported_actions=buttons,policy_mask=buttons if empty else None,
                              action_gaps=() if empty else ('occupied_smith_inventory_controls_not_exhaustively_checked',))
        return self._current

    def _r7_grid_discard(self,p,action):
        track=p is getattr(self,'_shifted_grid',None) and p.mapped is None
        f=super()._r7_grid_discard(p,action)
        if track:
            shadow=self._shifted_fire
            # Apply the player's real discard to the saved menu too. Cancel preserves its new belt and clock.
            aid=75+action-105
            require(shadow.is_valid(aid) and shadow.step(aid) and shadow.steps+1==self._source._env.steps,
                    'Potion discard no longer belongs to the retained campfire')
        return f

    def _return_shifted(self,p,current):
        require(p.raw is self._raw is self._source._current and p.base.engine_steps==self._source._env.steps
                and current_deck(self)==p.cards,'Stale smith grid')
        self._current=None
        rule().return_to_fire(self._source._env,self._shifted_fire)
        raw=self._source._capture()
        inner=self._inner
        inner._core._current=_model_frame(raw)
        frame=inner._sync(inner.delegate._capture(inner._core._current))
        self._sync(self._publish_inner(frame),None)
        result=self._current
        a,b=result.state.vector,p.offer.state.vector
        require(result.page==p.offer.page and a[:17]==b[:17] and a[17:22]==current.state.vector[17:22]
                and a[22:322]==b[22:322] and a[322:898]==b[322:898] and current_deck(self)==p.cards
                and quoted(self,result,raw,110),'Reopened a different campfire or changed cards')
        self._shifted_grid=self._shifted_fire=self._r7_picker=None
        return result

    def step(self,action_id,*,frame_id,action_version):
        with self._lock:
            f=self._current
            p=getattr(self,'_shifted_grid',None)
            if (p is not None and f is not None and f.page==PREFIX+'GRID' and p is self._r7_picker and action_id==173):
                if frame_id!=f.frame_id:raise StaleFrameError('This campfire decision expired')
                if action_version!=POLICY_VERSION or not isinstance(action_id,Integral):
                    raise InterfaceMismatch('Expected the current cancel control')
                return self._return_shifted(p,f)
            is_smith=quoted(self,f,self._raw,action_id) if self._raw is self._source._current else False
            if is_smith:
                clone=self._source._env.clone()
                cards=current_deck(self)
            after=super().step(action_id,frame_id=frame_id,action_version=action_version)
            if not is_smith or after.page!='GRID_UNVERIFIED':return after
            v,w=f.state.vector,after.state.vector;raw=self._raw
            if (w[:6]!=v[:6] or w[16:26]!=v[16:26] or w[32:322]!=v[32:322] or current_deck(self)!=cards
                    or after.engine_steps!=f.engine_steps+1):return after
            slots=positions(self,after,raw,cards,3)
            if not slots:return after
            p=self._r7_picker=Picker(3,'REST',f,after,raw,cards,slots,tuple(range(len(slots))))
            self._shifted_grid,self._shifted_fire=p,clone
            return self._r7_grid_list(p)
