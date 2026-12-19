"""Resolve original one-card discard requests with settled corpses, and Curl Up on lethal area damage."""
from dataclasses import replace

from ..death_family import session as family
from .powers import GREMLIN, SENTRY, VALID
from ..combat_edges.last_stops import session as curled

ALL_OUT = family.schema()["enums"]["CardId"]["ALL_OUT_ATTACK"]+1
LICES = {family.MONSTERS[k]+1 for k in curled.LICE}


def attach(owner):
    node=owner
    while not isinstance(node,family.r3.TransitionSession):
        node=next((vars(node)[key] for key in ("delegate","base","owner") if key in vars(node)),None)
        if node is None:
            raise family.r3.InterfaceMismatch("Missing combat controls")
    pages=node.pages
    if pages._source is not None or getattr(pages,"_r7_corpse_discard",False):
        raise family.r3.InterfaceMismatch("Attach once before starting a game")
    previous=pages._publish
    curl={}

    def publish(frame):
        nonlocal curl
        before=pages._source
        action=getattr(pages,"_last_action",None)
        result=previous(frame)
        v=frame.state.vector
        if (before is None or frame.done or frame.page!="DELEGATED" or v[5:8]!=(20,9,1)
                or before.state.vector[3:8]!=v[3:8]):
            curl={}
            return result
        engine=pages._backing
        raw=engine._raw
        if (raw is not engine._source._current or pages._source is not frame or frame.engine_steps!=raw.engine_steps
                or raw.raw_base[993:1253]!=v[993:1253] or frame.policy_mask!=frame.supported_actions or frame.action_gaps):
            return result
        a=before.state.vector
        dead=[i for i in range(5) if v[993+52*i] and v[994+52*i]==0 and v[997+52*i]]
        if not dead:
            curl={}
            return result
        for j in dead:
            k=993+52*j
            if (isinstance(action,int) and 0<=action<10 and a[1253+6*action]==ALL_OUT
                    and a[902]==v[902] and a[k] in LICES and a[k]==v[k] and a[k+1]>0 and not a[k+3]
                    and a[k+curled.CURL]==v[k+3]>0 and not v[k+curled.CURL]):
                curl[j]=(a[k+2],int(a[k+curled.CURL]),int(v[902]))
        hand=raw.hand_order.active and raw.choice_metadata["selection"]["task_name"]=="DISCARD"
        if not curl and not (hand and all(a[994+52*j]==0 for j in dead)):
            return result
        w=family.r3.ordinary.observer().inspect(engine._source._env)
        if (w["physical_order"]!=list(range(len(w["rows"]))) or w["card_queue"]
                or hand and (w["input"]!=2 or w["queue"]!=1)
                or not hand and (w["input"]!=1 or w["queue"])):
            return result
        if hand:
            meta=raw.choice_metadata["selection"]
            if meta["pick_count"]!=1 or meta["can_pick_zero"] or meta["can_pick_any_number"]:
                return result
        actors=[dict(row) for row in w["rows"]]
        values=list(v)
        for j in dead:
            k=993+52*j
            if j in curl and actors[j]["block"]==curl[j][1] and v[k+2]==curl[j][0]:
                actors[j]["block"]=values[k+3]=0
            if "ANGRY" in actors[j]["powers"] and (v[k]!=GREMLIN or a[k+1]>0):
                return result
            if "METALLICIZE" in actors[j]["powers"] and v[k]!=SENTRY:
                return result
        settled=VALID(replace(frame,state=replace(frame.state,vector=tuple(values))),dict(w,rows=actors))
        if not settled or set(settled[0])!=set(dead) or settled[1] or not family.checked_bindings(frame,raw,engine._source._env,set(dead),hand):
            return result
        values=list(result.state.vector)
        for j in dead:
            k=993+52*j
            if a[k+1]==0:
                values[k+10:k+52]=[0]*42
            if j in curl and v[k+2]==curl[j][0]:
                values[k+3]=0
                if a[k+1]>0:
                    values[k+curled.CURL]=curl[j][1]
        partial=hand and bool(raw.hand_order.selected)
        gaps=("additional_hand_replacement_unverified",) if partial else ()
        pages.phase=family.r3.phase.CLEAR
        pages._current=replace(result,state=replace(result.state,vector=tuple(values)),supported_actions=frame.supported_actions,
                               policy_mask=None if gaps else frame.supported_actions,action_gaps=gaps)
        return pages._current

    pages._r7_corpse_discard=True
    pages._publish=publish
    return owner
