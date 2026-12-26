"""Preserve the lethal hit's target and original Angry strength before the corpse is cleaned up."""
from dataclasses import replace
from ..ordinary_followup import powers as prior
from ..death_family import session as family
from ..combat_edges.campaign_stops import enemy_turn

CARDS={family.schema()["enums"]["CardId"][name]+1 for name in ("SNEAKY_STRIKE","SWIFT_STRIKE","DAGGER_THROW")}


def attach(owner):
    layer=owner
    while not isinstance(layer,family.r3.TransitionSession):
        layer=next((vars(layer)[k] for k in ("delegate","base","owner") if k in vars(layer)),None)
        if layer is None:raise family.r3.InterfaceMismatch("Missing combat settlement owner")
    pages=layer.pages;old=pages._publish
    if pages._source is not None or getattr(pages,"_lethal_gremlin",False):
        raise family.r3.InterfaceMismatch("Install before the first game decision")
    deaths={}
    def publish(f):
        before=pages._source
        result=old(f)
        if (before is None or f.done or f.page!="DELEGATED" or f.state.vector[6:8]!=(9,1)
                or before.state.vector[3:9]!=f.state.vector[3:9]):
            deaths.clear()
            return result
        a,b=before.state.vector,f.state.vector
        action=getattr(pages,"_last_action",None)
        if type(action) is int and 10<=action<60 and a[1253+6*(action%10)] in CARDS:
            j=action//10-1;off=993+52*j
            if (a[off]==b[off]==prior.GREMLIN and a[off+1]>0 and b[off+1]==0 and b[off+4]
                    and a[off+2]==b[off+2] and not a[off+3] and a[902]==b[902]
                    and a[off+prior.ANGRY]==b[off+prior.ANGRY]>0
                    and b[off+prior.STRENGTH]==a[off+prior.STRENGTH]+a[off+prior.ANGRY]):
                deaths[j]=(a[902],a[off+prior.STRENGTH])
        if not deaths or result.policy_mask is not None or pages._source is not f:return result
        engine=pages._backing;raw=engine._raw;core=engine._source._env
        if raw is not engine._source._current or raw.engine_steps!=f.engine_steps or raw.raw_base[993:1253]!=b[993:1253]:
            return result
        w=family.r3.ordinary.observer().inspect(core)
        state=prior.VALID(f,w)
        if not state or state[1]:return result
        dead=set(state[0])
        if not set(deaths)<=dead or any("ANGRY" in w["rows"][i]["powers"] and i not in deaths for i in dead):
            return result
        hand=w["input"]==2 and raw.hand_order.active and raw.choice_metadata["selection"]["task_name"]=="DISCARD"
        if not ((hand and w["queue"]<=1) or (w["input"]==1 and not w["queue"])):return result
        if f.action_gaps or f.policy_mask!=f.supported_actions or not family.checked_bindings(f,raw,core,dead,hand):
            return result
        values=list(result.state.vector)
        for i,(turn,strength) in deaths.items():
            off=993+52*i
            if b[902]==turn:values[off+prior.STRENGTH]=strength
            else:values[off+10:off+52]=[0]*42
        gaps=("additional_hand_replacement_unverified",) if hand and raw.hand_order.selected else ()
        pages.phase=family.r3.phase.CLEAR
        pages._current=replace(result,state=replace(result.state,vector=tuple(values)),supported_actions=f.supported_actions,
                               policy_mask=None if gaps else f.supported_actions,action_gaps=gaps)
        return pages._current
    pages._lethal_gremlin=True;pages._publish=publish
    return owner
