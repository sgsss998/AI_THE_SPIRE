"""Preserve a single-card picker, pending choice and campfire when a potion is used."""
from dataclasses import replace
from numbers import Integral
from experiments.hand_binding_v3.model_env import _model_frame
from experiments.policy_neow_cards.session import require
from experiments.wing_removal_640.session import current_deck
from silent_env.interface import InterfaceMismatch
from silent_env.action193 import choice_action
from silent_env.runtime import StaleFrameError
from ..grids.session import PREFIX, origin, positions
from ..smith.session import rule
from ..reward_family.ordinary_belt import OrdinaryBelt,unchanged_rewards
from ..shop_range.followup import effects
from ..shop_range import session as pot


class InventoryGridMixin:
    def _r7_grid_page(self,pick,base,values,phase,buttons):
        f=super()._r7_grid_page(pick,base,values,phase,buttons)
        raw=pick.raw if pick.mapped is None else pick.final_raw
        if (raw is not self._source._current or not 1<=raw.raw_base[16]<=5
                or set(f.action_gaps)-{"remaining_grid_potion_or_rest_cancel"}):
            return f
        v=raw.raw_base
        if not any(v[17:22]) and pick.offer is not getattr(self,"_inventory_fire",None):
            return f
        avail={i for i,b in enumerate(f.supported_actions) if b}
        if phase=="GRID":
            expected={choice_action(i) for i in range(len(pick.positions))}
            if pick.label=="REST":
                expected.add(173)
                if getattr(self,"_inventory_fire",None) is pick.offer:
                    avail.add(173)
        elif phase=="PREVIEW":
            expected={172,173}
        else:
            expected={171 if pick.label=="REST" else 110}
        use={}
        raw_links={(b.policy_id,b.simulator_id) for b in raw.bindings if b.operation=="fixed"}
        for j,bottle in enumerate(v[17:17+int(v[16])]):
            if not bottle:
                continue
            expected.add(105+j)
            if bottle not in pot.OUTSIDE:
                continue
            aid,eid=70+j,50+5*j
            expected.add(aid)
            if (aid,eid) not in raw_links or not raw.backend_mask[eid]:
                continue
            trial=self._source._env.clone()
            rng=effects.reader().streams(trial)[0] if bottle==effects.BREW else None
            if trial.is_valid(eid) and trial.step(eid):
                w=tuple(trial.observe())
                if unchanged_rewards(v,w,j) and OrdinaryBelt._drink(v,w,j,rng,trial):
                    avail.add(aid)
                    use[aid]=eid
        mask=tuple(i in avail for i in range(len(f.supported_actions)))
        self._grid_drinks=raw,use
        complete=avail==expected
        self._current=replace(f,supported_actions=mask,policy_mask=mask if complete else None,
                              action_gaps=() if complete else ("remaining_grid_potion_or_rest_cancel",))
        return self._current

    def _use_grid_potion(self,p,raw,aid,eid):
        v=raw.raw_base
        slot=aid-70
        env=self._source._env
        rng=effects.reader().streams(env)[0] if v[17+slot]==effects.BREW else None
        require(env.is_valid(eid) and env.step(eid) and env.steps==raw.engine_steps+1,"Grid potion failed")
        now,base=self._refresh(raw,eid)
        w=now.raw_base
        require(unchanged_rewards(v,w,slot) and OrdinaryBelt._drink(v,w,slot,rng,env)
                and (p.mapped is not None or current_deck(self)==p.cards),
                "Potion altered the map, picker or a different resource")
        if p.mapped is not None:
            require(base.page==p.mapped.page and w[6]==5,"Drinking left the current map")
            p.final_raw,p.mapped=now,base
            f=self._r7_grid_result(p)
            return f
        require(positions(self,base,now,p.cards,p.task)==p.positions,"Grid potion changed displayed physical cards")
        p.raw,p.base=now,base
        return self._r7_grid_list(p)

    def _r7_grid_result(self,p):
        f=super()._r7_grid_result(p)
        raw=p.final_raw
        if f.page==PREFIX+"LEAVE" and raw is self._source._current:
            v=list(f.state.vector)
            v[:3]=raw.raw_base[:3]
            self._current=replace(f,state=replace(f.state,vector=tuple(v)))
        return self._current

    def _return_inventory_fire(self,p):
        raw=p.raw
        shadow=self._inventory_shadow
        env=self._source._env
        require(current_deck(self)==p.cards and shadow.steps+1==env.steps and raw is self._source._current,"Campfire moved")
        expected=tuple(shadow.observe())
        rule().return_to_fire(env,shadow)
        now=self._source._capture()
        require(now.raw_base==expected,"Returning to Smith changed resources or room")
        inner=self._inner
        inner._core._current=_model_frame(now)
        restored=inner._sync(inner.delegate._capture(inner._core._current))
        self._sync(self._publish_inner(restored),None)
        f=self._current
        require(f.page==p.offer.page and f.state.vector[:26]==expected[:26] and f.state.vector[322:898]==p.offer.state.vector[322:898],
                "Original campfire actions or deck changed")
        self._r7_picker=self._inventory_fire=self._inventory_shadow=None
        return f

    def step(self,aid,*,frame_id,action_version):
        with self._lock:
            f=self._current
            p=getattr(self,"_r7_picker",None)
            if f is not None and f.page=="DELEGATED" and aid==111 and any(f.state.vector[17:22]) and origin(f,self._raw,aid)==(3,"REST"):
                self._inventory_fire=f
                self._inventory_shadow=self._source._env.clone()
            if p is None or f is None or not f.page.startswith(PREFIX) or isinstance(aid,bool) or not isinstance(aid,Integral):
                return super().step(aid,frame_id=frame_id,action_version=action_version)
            raw=p.raw if p.mapped is None else p.final_raw
            cache=getattr(self,"_grid_drinks",(None,{}))
            drink=cache[1].get(aid) if cache[0] is raw else None
            fire=p.offer is getattr(self,"_inventory_fire",None) and p.mapped is None
            cancel=fire and p.selected is None and aid==173 and f.supported_actions[173]
            if drink is None and not cancel and not (fire and 105<=aid<110 and f.supported_actions[aid]):
                return super().step(aid,frame_id=frame_id,action_version=action_version)
            if f.frame_id!=frame_id or raw is not self._raw or self._source._current is not raw:
                raise StaleFrameError("Grid inventory changed")
            if action_version!=f.action_version:
                raise InterfaceMismatch("Unexpected grid action version")
            if cancel:
                return self._return_inventory_fire(p)
            if fire:
                shadow=self._inventory_shadow
                eid=drink if drink is not None else 75+aid-105
                require(shadow.is_valid(eid),"Original campfire cannot take this potion input")
            f=self._use_grid_potion(p,raw,aid,drink) if drink is not None else super().step(aid,frame_id=frame_id,action_version=action_version)
            if fire:
                require(shadow.step(eid) and shadow.steps+1==self._source._env.steps and tuple(shadow.observe())[:3]==f.state.vector[:3],
                        "Campfire potion replay disagrees")
            return f
