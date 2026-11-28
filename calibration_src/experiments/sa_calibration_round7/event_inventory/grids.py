"""Keep the exact permanent card and event phase while a player discards a potion."""
from dataclasses import replace
from numbers import Integral
from types import SimpleNamespace
from experiments.action193_grid.session import witness
from experiments.permanent_grid193.session import source_slot
from experiments.policy_neow_cards.session import require
from experiments.reward_mask_parity193.session import POTION_IDS, OUTSIDE
from experiments.sa_calibration_round2.frontiers.session import camp_positions
from experiments.wing_removal_640.session import candidates, current_deck
from silent_env.action193 import choice_action
from silent_env.interface import InterfaceMismatch
from silent_env.runtime import StaleFrameError
from ..grid_controls.inventory import InventoryGridMixin


class CardInventory:
    def _card_inventory_page(self,f,p,raw,buttons):
        if raw is not self._raw or raw is not self._source._current or raw.engine_steps!=f.engine_steps:
            return f
        v=raw.raw_base
        slots=int(v[16])
        if not 1<=slots<=5 or any(v[17+slots:22]):
            return f
        drops=set()
        links={(b.policy_id,b.simulator_id) for b in raw.bindings if b.operation=="fixed"}
        for j,item in enumerate(v[17:17+slots]):
            if not item:
                continue
            if item not in POTION_IDS-OUTSIDE or not raw.backend_mask[75+j] or (105+j,75+j) not in links:
                return f
            drops.add(105+j)
        current={i for i,on in enumerate(f.supported_actions) if on}
        if not current<=buttons or (buttons-current)-{173}:
            return f
        values=list(f.state.vector)
        values[17:22]=v[17:22]
        mask=tuple(i in buttons or i in drops for i in range(len(f.supported_actions)))
        self._current=replace(f,state=replace(f.state,vector=tuple(values)),supported_actions=mask,policy_mask=mask,action_gaps=())
        return self._current

    def _show_upgrade(self):
        f=super()._show_upgrade()
        u=self._upgrade
        if not u or camp_positions(u.raw,u.base,self._source._backend,witness().describe(self._source._env))!=u.positions:
            return f
        if u.selected is not None:
            return self._card_inventory_page(f,u,u.raw,{172,173})
        buttons={choice_action(i) for i in range(len(u.positions))}
        if u.origin==(7,0):
            if getattr(self,"_old_smith_offer",None) is None or getattr(self,"_old_smith_shadow",None) is None:
                return f
            buttons.add(173)
        return self._card_inventory_page(f,u,u.raw,buttons)

    def _commit_upgrade(self):
        f=super()._commit_upgrade()
        u=self._upgrade
        if f.page=="PERMANENT_UPGRADE_RESULT" and u is not None and u.next_raw is self._raw:
            button=171 if u.origin[0]==7 else 110
            return self._card_inventory_page(f,u,u.next_raw,{button})
        return f

    def _wing_page(self,base,v,name,actions):
        f=super()._wing_page(base,v,name,actions)
        p=self._wing
        if p is None or name not in ("WING_REMOVE_GRID","WING_REMOVE_PREVIEW"):
            return f
        raw=p.final_raw if p.map is not None else p.raw
        if p.map is None and candidates(self,p.base,raw,p.cards)!=p.positions:
            return f
        return self._card_inventory_page(f,p,raw,set(actions))

    def _drop_from_cards(self,f,action,upgrade):
        p=self._upgrade if upgrade else self._wing
        post=(p.next_map if upgrade else p.map) is not None
        raw=(p.next_raw if upgrade else p.final_raw) if post else p.raw
        env=self._source._env
        slot=action-105
        eid=75+slot
        old=raw.raw_base
        cards=current_deck(self)
        shadow=getattr(self,"_old_smith_shadow",None) if upgrade and p.origin==(7,0) and not post else None
        require(raw is self._raw and raw is self._source._current and env.steps==raw.engine_steps
                and (shadow is None or shadow.is_valid(eid)) and env.is_valid(eid),"Potion or permanent-card list changed")
        self._current=None
        require(env.step(eid) and env.steps==raw.engine_steps+1,"Card screen discard did not advance exactly once")
        now,base=self._refresh(raw,eid)
        new=now.raw_base
        require(old[17+slot] and new[17+slot]==0 and new[:17+slot]==old[:17+slot]
                and new[18+slot:898]==old[18+slot:898] and cards==current_deck(self),"Discard changed a different item or card")
        if shadow is not None:
            require(shadow.step(eid) and shadow.steps+1==env.steps and tuple(shadow.observe())[17:22]==new[17:22],"Campfire inventory changed")
        if post:
            if upgrade:p.next_map,p.next_raw=base,now
            else:p.map,p.final_raw=base,now
            values=list(f.state.vector)
            values[17:22]=new[17:22]
            button=171 if upgrade and p.origin[0]==7 else 110
            if upgrade:
                result=self._upgrade_page(base,f.page,values,(button,))
                return self._card_inventory_page(result,p,now,{button})
            return self._wing_page(base,values,f.page,(button,))
        p.base,p.raw=base,now
        if upgrade:
            require(camp_positions(now,base,self._source._backend,witness().describe(env))==p.positions,"The physical upgrade list changed")
            return self._show_upgrade()
        require(candidates(self,base,now,p.cards)==p.positions,"Golden Wing changed the deck slots")
        return self._wing_list()

    def step(self,action,*,frame_id,action_version):
        with self._lock:
            f=self._current
            if (f and f.page=="DELEGATED" and self._raw is self._source._current and action==111
                    and source_slot(f,self._raw,action)==(7,0)):
                self._old_smith_offer=f
                self._old_smith_shadow=self._source._env.clone()
            if f and (f.page.startswith("PERMANENT_UPGRADE_") or f.page.startswith("WING_")) and isinstance(action,Integral) and not isinstance(action,bool):
                upgrade=f.page.startswith("PERMANENT_UPGRADE_")
                drop=105<=action<110 and f.supported_actions[action]
                cancel=upgrade and f.page=="PERMANENT_UPGRADE_GRID" and action==173 and f.supported_actions[173]
                if drop or cancel:
                    if f.frame_id!=frame_id:
                        raise StaleFrameError("Permanent-card choice has expired")
                    if f.action_version!=action_version:
                        raise InterfaceMismatch("Invalid action version on permanent-card screen")
                    if drop:return self._drop_from_cards(f,action,upgrade)
                    u=self._upgrade
                    require(u and u.origin==(7,0) and u.selected is None and self._old_smith_offer is not None,"Campfire has changed")
                    self._inventory_shadow=self._old_smith_shadow
                    p=SimpleNamespace(offer=self._old_smith_offer,cards=current_deck(self),raw=u.raw)
                    restored=InventoryGridMixin._return_inventory_fire(self,p)
                    self._upgrade=self._old_smith_offer=self._old_smith_shadow=None
                    return restored
            return super().step(action,frame_id=frame_id,action_version=action_version)
