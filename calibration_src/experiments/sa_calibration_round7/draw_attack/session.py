"""Bind Secret Weapon's displayed attack to the exact physical occurrence in the draw pile."""
from dataclasses import replace
from functools import lru_cache
from numbers import Integral
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from silent_env.action193 import choice_action
from ..combat_edges.campaign_stops.skills import session as skills

GRID="R7_SECRET_WEAPON_GRID"
WEAPON=skills.CARDS["SECRET_WEAPON"]+1

@lru_cache(maxsize=1)
def probe():
    with TemporaryDirectory() as dest:
        return skills.build(dest,Path(__file__).with_name("positions.cpp"),"_r7_draw_attack_slots")


def menu(engine,frame):
    raw=engine._raw
    if (frame.page!="DELEGATED" or frame.done or raw is not engine._source._current or
            frame.engine_steps!=raw.engine_steps or frame.state.vector[6:8]!=(9,1)):
        return None
    meta=raw.choice_metadata
    task=meta["selection"]
    if (task["task_name"]!="SECRET_WEAPON" or not task["combat_select_active"] or task["multi_task"]
            or task["input_state"]!=2 or task["can_pick_zero"] or task["can_pick_any_number"]
            or raw.packet_sha256!=meta["packet_sha256"]):
        return None
    cards=skills.previous.cards(engine)
    hand,_,draw,*_=cards
    slots=tuple(probe().grid(engine._source._env,frame.engine_steps))
    native=skills.previous.schema()["native_card_types"]
    attacks={i for i,c in enumerate(draw) if native.get(str(c[0]-1))=="ATTACK"}
    if (len(hand)>=10 or not 2<=len(slots)<=64 or len(slots)!=len(attacks) or set(slots)!=attacks
            or len(meta["choices"])!=len(slots) or {i for i,on in enumerate(raw.backend_mask) if on}!=set(range(81,81+len(slots)))):
        return None
    for i,(pos,row) in enumerate(zip(slots,meta["choices"],strict=True)):
        cid,_,up,*_=draw[pos]
        ref=row["source_ref"]
        offset=322+6*i
        if (not row["legal"] or not row["described"] or row["kind_name"]!="CARD" or
                (row["slot"],row["sim_action"],ref["container"],ref["public_slot"],ref["base_offset"])!=(i,81+i,"displayed_draw_grid",i,offset)
                or frame.state.vector[offset:offset+6]!=(1,cid,up,0,0,1)):
            return None
    return raw,cards,slots


commit=_local_dependencies(skills.SkillPickerMixin.step,GRID=GRID,probe=probe)

class AttackPicker:
    def step(self,action,*,frame_id,action_version):
        with self._lock:
            before=self._current
            if before is not None and before.page==GRID:
                return commit(self,action,frame_id=frame_id,action_version=action_version)
            after=super().step(action,frame_id=frame_id,action_version=action_version)
            if (before is None or not isinstance(action,Integral) or isinstance(action,bool) or
                    not 0<=action<10 or before.state.vector[1253+6*action]!=WEAPON or
                    before.state.vector[3:10]!=after.state.vector[3:10] or after.engine_steps!=before.engine_steps+1):
                return after
            checked=menu(self,after)
            if checked is None:return after
            self._r7_skill_grid=checked
            v=list(after.state.vector)
            v[27:29]=[1,0]
            ids={choice_action(j) for j in range(len(checked[2]))}
            mask=tuple(i in ids for i in range(len(after.supported_actions)))
            gap=("combat_selection_inventory_unverified",) if any(v[17:22]) else ()
            self._current=replace(after,frame_id=str(uuid4()),page=GRID,state=replace(after.state,vector=tuple(v)),
                supported_actions=mask,policy_mask=None if gap else mask,action_gaps=gap)
            return self._current
