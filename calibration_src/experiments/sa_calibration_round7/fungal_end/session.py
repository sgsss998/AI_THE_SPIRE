"""Publish end-turn when the witnessed spore settlement leaves only unaffordable basic-cost cards."""
from dataclasses import replace
from experiments.natural_death_parity193 import session as spores
from silent_env.observation import schema
from ..death_family import session as family

CARDS = schema()["enums"]["CardId"]
SINGLE_COST_SKILLS = {CARDS[name]+1 for name in ("CLOAK_AND_DAGGER", "OUTMANEUVER")}


def exhausted(frame, engine):
    v = frame.state.vector
    raw = engine._raw
    if (frame.done or frame.page != "DELEGATED" or frame.action_gaps != ("spore_full_mask_unverified",)
            or frame.policy_mask is not None or v[4:10]!=(1,20,9,1,5,0)
            or v[901] or any(v[17:22]) or int(v[23])!=1 or v[32]!=spores.RING
            or v[spores.VULNERABLE]!=2 or raw is not engine._source._current
            or raw.engine_steps!=frame.engine_steps or any(bit for i,bit in enumerate(frame.supported_actions) if i!=170)
            or not frame.supported_actions[170]):
        return False
    if any(raw.raw_base[i]!=v[i] for i in (901,902,spores.VULNERABLE)) or raw.raw_base[1253:1313]!=v[1253:1313]:
        return False
    hand = [v[i:i+6] for i in range(1253,1313,6) if v[i]]
    if not hand or not all(z[0] in SINGLE_COST_SKILLS and z[2:]==(1,0,0,0) for z in hand):
        return False
    env = engine._source._env
    w = family.r3.ordinary.observer().inspect(env)
    actors=w["rows"]
    if (w["steps"]!=frame.engine_steps or w["input"]!=1 or not w["undecided"] or not w["in_battle"]
            or w["alive"]!=1 or w["physical_order"]!=[0,1] or len(actors)!=2
            or any(w[k] for k in ("queue","card_queue","end_queued","turn_ended","over","has_horn","has_specimen"))):
        return False
    dead=[i for i,a in enumerate(actors) if a["id"]=="FUNGI_BEAST" and a["hp"]==0 and a["powers"].get("SPORE_CLOUD")==2]
    if len(dead)!=1:return False
    i=dead[0]; live=actors[1-i]
    return (not actors[i]["targetable"] and not actors[i]["half_dead"] and live["id"]=="SPIKE_SLIME_M"
        and live["hp"]>0 and live["targetable"] and not any(a["escaping"] or a["will_escape"] for a in actors)
        and family.checked_bindings(frame,raw,env,{i},False))


def project(frame,engine):
    if exhausted(frame,engine):
        return replace(frame,policy_mask=frame.supported_actions,action_gaps=())
    return frame
