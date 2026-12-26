"""Three original shrines that remove exactly the chosen permanent card."""
from dataclasses import replace
from functools import lru_cache
import json
from numbers import Integral
from pathlib import Path

from experiments.common_relic193.hidden import verify as random_read
from experiments.common_relic193.rules import relic_id
from experiments.permanent_grid193.session import bound,deck
from experiments.policy_event_integration.session import load_extension
from experiments.policy_neow_cards.session import require
from experiments.wing_removal_640.session import current_deck,UNREVIEWED_RELICS
from silent_env.action193 import POLICY_VERSION
from silent_env.interface import InterfaceMismatch
from silent_env.runtime import StaleFrameError,UnverifiedSemanticsError
from ...grids.session import EVENT,DOLL,Picker,positions,PREFIX

TIERS=json.loads(Path(__file__).with_name("TIERS.json").read_bytes())
WHEEL,WING,FIRE=(EVENT[k] for k in ("WHEEL_OF_CHANGE","WING_STATUE","BONFIRE_SPIRITS"))
SHRINES=("WHEEL_OF_CHANGE","WING_STATUE","BONFIRE_SPIRITS")
INTRO,ACCEPT=PREFIX+"SHRINE_INTRO",PREFIX+"SHRINE_ACCEPT"
POOP=relic_id("SPIRIT_POOP")
CIRCLET=relic_id("CIRCLET")
HEALING={relic_id(k) for k in ("MAGIC_FLOWER","MARK_OF_THE_BLOOM")}
observer=lru_cache(maxsize=1)(lambda:load_extension(random_read.BUILD,random_read.PIN))


def source(frame,raw,action):
    if not isinstance(action,Integral) or isinstance(action,bool) or not frame or frame.page!="DELEGATED" or not bound(raw) or raw.engine_steps!=frame.engine_steps:
        return None
    v=frame.state.vector
    if v[5]!=20 or v[4]!=1 or v[7]!=0 or not 110<=action<117:
        return None
    hand=set(v[32:112:2])
    if DOLL in hand:
        return None
    b=next((b for b in raw.bindings if b.policy_id==action),None)
    if not b:return None
    if v[6]==5 and b.operation=="choose_map_node" and not (HEALING&hand):
        return "BONFIRE_SPIRITS"
    if (action!=110 or (b.simulator_id,b.choice_row,b.operation)!=(81,0,"choose_event_option")
            or v[6:9]!=(1,0,3) or v[322:328]!=(8,0,0,0,0,1)):
        return None
    if v[9]==WHEEL:return "WHEEL_OF_CHANGE"
    if v[9]==WING and v[0]>7 and not (UNREVIEWED_RELICS&hand):return "WING_STATUE"
    return None


class ShrineRemovalMixin:
    def _shrine_offer(self,p,stage):
        v=list(p.offer.state.vector)
        v[:3]=p.base.state.vector[:3]
        v[6:10]=[1,0,3,EVENT[p.label]]
        v[26:29]=[0]*3
        v[322:706]=[8,0,0,0,0,1]+[0]*378
        v[1769]=1
        v[2683:2748]=[2]+[0]*64
        v[2968:3114]=[2,0 if stage=="SHRINE_INTRO" else 1]+[0]*144
        if stage=="SHRINE_ACCEPT":
            v[2970]=128;v[2978]=1
        return self._r7_grid_page(p,p.base,v,stage,(110,))

    def _r7_grid_result(self,p):
        f=super()._r7_grid_result(p)
        if p.label not in SHRINES:return f
        v=list(f.state.vector)
        v[6:10]=[1,0,3,EVENT[p.label]]
        v[23]=p.mapped.state.vector[23]
        v[32:112]=p.mapped.state.vector[32:112]
        v[1762]=v[23]
        v[2968:2970]=[2,2]
        self._current=replace(f,state=replace(f.state,vector=tuple(v)))
        return self._current

    def _r7_grid_commit(self,p):
        if p.label!="BONFIRE_SPIRITS":return super()._r7_grid_commit(p)
        env=self._source._env
        idx=p.positions[p.selected]
        tier=TIERS[self._source._backend.CARD_IDS[p.cards[idx][0]-1]]
        old=p.base.state.vector
        hp,maximum,gold=old[:3]
        held=[(int(old[i]),int(old[i+1])) for i in range(32,112,2) if old[i]]
        if tier=="rare":maximum+=10
        if tier in ("uncommon","rare"):hp=maximum
        if tier in ("special","common"):hp=min(maximum,hp+5)
        if tier=="curse":
            held.append((CIRCLET if POOP in dict(held) else POOP,0))
        if self._source._backend.CARD_IDS[p.cards[idx][0]-1]=="Parasite":
            maximum=max(1,maximum-3)
            hp=min(hp,maximum)
        sim=81+p.selected
        self._current=None
        require(env.is_valid(sim) and env.step(sim) and env.steps==p.raw.engine_steps+1,"The sacrifice was not consumed exactly once")
        raw,post=self._refresh(p.raw,sim)
        w=post.state.vector
        expected=p.cards[:idx]+p.cards[idx+1:]
        require(w[6]==5 and w[:6]==(hp,maximum,gold,*old[3:6]) and current_deck(self)==expected
                and w[16:22]==old[16:22] and w[22]==len(expected) and deck(w)==tuple(c[:2] for c in expected)
                and [(w[i],w[i+1]) for i in range(32,112,2) if w[i]]==held,"Unexpected sacrifice reward or surviving deck")
        p.mapped,p.final_raw=post,raw
        return self._r7_grid_result(p)

    def step(self,action_id,*,frame_id,action_version):
        with self._lock:
            f=self._current
            if f and f.page in (INTRO,ACCEPT):
                p=self._r7_picker
                if f.frame_id!=frame_id or self._source._current is not p.raw or self._raw is not p.raw:
                    raise StaleFrameError("Expired sacrifice or prayer")
                if action_version!=POLICY_VERSION:raise InterfaceMismatch("Expected A193")
                if not isinstance(action_id,Integral) or isinstance(action_id,bool) or not 0<=action_id<193 or not f.supported_actions[action_id]:
                    raise UnverifiedSemanticsError("Unavailable shrine control")
                if 105<=action_id<110:
                    self._r7_grid_discard(p,action_id)
                    return self._shrine_offer(p,f.page[len(PREFIX):])
                if f.page==INTRO:return self._shrine_offer(p,"SHRINE_ACCEPT")
                return self._r7_grid_list(p)
            orig=source(f,self._raw,action_id) if self._raw is self._source._current else None
            before=current_deck(self) if orig else None
            after=super().step(action_id,frame_id=frame_id,action_version=action_version)
            if orig=="WHEEL_OF_CHANGE" and after.page=="DELEGATED" and after.state.vector[6:10]==(1,0,3,WHEEL):
                # The spin has now happened. The low-level state still awaits acceptance.
                _,s0,s1=observer().audit(self._source._env)["all_rng"][6]
                if ((((s0+s1)&((1<<64)-1))>>1)%6)==4:
                    v=list(after.state.vector)
                    v[1769]=1
                    v[2968:3114]=[2,1,128,0,0,0,0,0,0,0,1]+[0]*135
                    self._current=replace(after,state=replace(after.state,vector=tuple(v)))
                    return self._current
            if not orig or after.page!="GRID_UNVERIFIED":return after
            old=f.state.vector;v=after.state.vector
            task=8 if orig=="BONFIRE_SPIRITS" else 4
            if v[26:29]!=(task,1,0) or current_deck(self)!=before or after.engine_steps!=f.engine_steps+1:return after
            if v[16:24]!=old[16:24] or v[32:112]!=old[32:112] or before is None:return after
            if orig=="WING_STATUE" and v[:6]!=(old[0]-7,*old[1:6]):return after
            if orig=="WHEEL_OF_CHANGE" and (v[:6]!=old[:6] or old[2970]!=128):return after
            if orig=="BONFIRE_SPIRITS" and (v[3]!=old[3]+1 or v[4:6]!=old[4:6] or v[8]!=3):return after
            pos=positions(self,after,self._raw,before,task)
            if not pos:return after
            selectable=tuple(j for j,i in enumerate(pos) if task!=8 or
                (self._source._backend.CARD_IDS[before[i][0]-1] in TIERS and not (CIRCLET in v[32:112:2] and TIERS[self._source._backend.CARD_IDS[before[i][0]-1]]=="curse")))
            if not selectable:return after
            offer=after if task==8 else f
            p=self._r7_picker=Picker(task,orig,offer,after,self._raw,before,pos,selectable)
            if orig=="WHEEL_OF_CHANGE":return self._r7_grid_list(p)
            return self._shrine_offer(p,"SHRINE_INTRO" if task==8 else "SHRINE_ACCEPT")


def bind_prize(session):
    """Limit the old heal-prize observer to backing event screens that can still be spun."""
    from experiments.sa_calibration_round5.wheel.session import WheelSession

    class Wheel(WheelSession):
        def step(self,action,*,frame_id,action_version):
            with self._lock:
                f=self.current
                if f and f.page==PREFIX+"LEAVE" and f.state.vector[9]==WHEEL:
                    if frame_id!=f.frame_id:raise StaleFrameError("The wheel prize was already collected")
                    return self.show(self.delegate.step(action,frame_id=frame_id,action_version=action_version))
                return super().step(action,frame_id=frame_id,action_version=action_version)

    owner=session
    while "delegate" in vars(owner):
        child=owner.delegate
        if type(child) is WheelSession:
            if child.current is not None:raise InterfaceMismatch("Install the wheel guard before the first reset")
            owner.delegate=Wheel(child.engine,child.delegate)
            return session
        owner=child
    raise InterfaceMismatch("Expected the versioned wheel prize handler")
