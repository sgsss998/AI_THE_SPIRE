"""Retain witnessed combat deaths while another player decision is outstanding."""
from dataclasses import replace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from ...death_family import session as base
from ..residual import session as previous

POISON = base.STATUS["POISON"]
CURL = base.STATUS["CURL_UP"]
EXPLODE = base.STATUS["CORPSE_EXPLOSION"]
SPORE = base.STATUS["SPORE_CLOUD"]
LICE = {"GREEN_LOUSE", "RED_LOUSE"}
EXPLOSION_CHECK = _local_dependencies(base.casualties, RESIDUAL=base.RESIDUAL | {"CORPSE_EXPLOSION"})


def explosion_resolved(a, b, j, actors, aid):
    if aid != 170 or len(actors) != 2 or b[902] != a[902] + 1:
        return False
    i = 993 + 52*j
    t = 993 + 52*(1-j)
    # Poison acts once per monster. An unblocked explosion hits its companion
    # for the victim's maximum HP per stack during that same enemy turn.
    return (actors[j]["id"] == "ACID_SLIME_S" and actors[1-j]["id"] == "SPIKE_SLIME_M"
            and 0 < a[i+1] <= a[i+POISON] and 0 < a[i+EXPLODE] == b[i+EXPLODE]
            and not any((a[i+3], a[t+3], b[t+3]))
            and a[t+POISON] == b[t+POISON]+1
            and 0 < b[t+1] == a[t+1] - a[t+POISON] - a[i+2]*a[i+EXPLODE])


def receipts(a,b,aid,w,prior):
    recorded = {}
    for j,m in enumerate(w["rows"]):
        i=993+52*j
        if m["targetable"] or m["escaping"] or m["half_dead"] or m["hp"] or a[i]!=b[i] or a[i+2]!=b[i+2]:
            continue
        key=(tuple(b[3:6]),j,m["id"],m["max"])
        if a[i+1]==0:
            if key in prior:recorded[key]=prior[key]
            continue
        flags=set()
        if (m["id"] in LICE and isinstance(aid,int) and 10<=aid<60 and aid//10-1==j
                and a[i+CURL] == b[i+3] == m["block"] > 0 and a[i+3]==b[i+CURL]==0
                and a[902]==b[902]):
            flags.add("curl")
        if m["id"]=="FUNGI_BEAST" and spore_receipt(a,b,i):
            flags.add("spores")
        if w["has_specimen"] and a[i+POISON]==b[i+POISON]==0:
            flags.add("no_specimen_transfer")
        if b[i+EXPLODE] and explosion_resolved(a,b,j,w["rows"],aid):
            flags.add("explosion")
        if flags:recorded[key]=(flags,int(b[902]),int(a[i+CURL]))
    return recorded


def spore_receipt(a,b,i):
    return a[i+SPORE]==b[i+SPORE]==2 and a[902]==b[902] and b[previous.VULN]==a[previous.VULN]+2


def checked(frame,w,recorded,raw):
    values=list(frame.state.vector)
    actors=[dict(m) for m in w["rows"]]
    proofs={}
    has_explosion=has_spores=False
    specimen=w["has_specimen"]
    for j,m in enumerate(actors):
        if m["targetable"] or m["escaping"]:continue
        i=993+52*j
        key=(tuple(values[3:6]),j,m["id"],m["max"])
        flags,turn,amount=recorded.get(key,((),None,0))
        proofs[j]=(flags,turn,amount)
        if specimen and "no_specimen_transfer" not in flags:return None
        if m["block"] and "curl" in flags:
            if int(m["block"])!=amount:return None
            values[i+3]=m["block"]=0
        if m["powers"].get("CORPSE_EXPLOSION"):
            if "explosion" not in flags:return None
            has_explosion=True
        if m["id"]=="FUNGI_BEAST":
            if "spores" not in flags:return None
            has_spores=True
    if has_explosion and has_spores:return None
    meta=raw.choice_metadata["selection"]
    queue=w["card_queue"]
    if queue:
        if (queue!=1 or w["input"]!=2 or w["queue"]!=1 or not raw.hand_order.active
                or meta["task_name"]!="DISCARD" or meta["pick_count"]!=1 or not meta["multi_task"]):
            return None
    check=previous.FUNGI_CHECK if has_spores else EXPLOSION_CHECK if has_explosion else base.casualties
    out=check(replace(frame,state=replace(frame.state,vector=tuple(values))),
              dict(w,rows=actors,card_queue=0,has_specimen=False))
    return (out,proofs) if out else None


def attach(owner):
    node = owner
    while not isinstance(node,base.r3.TransitionSession):
        node = next((value for key,value in vars(node).items() if key in ("delegate","base","owner","_owner")), None)
        if node is None: raise base.r3.InterfaceMismatch("Missing combat decision owner")
    pages = node.pages
    if pages._source is not None or getattr(pages,"_last_deaths",False):
        raise base.r3.InterfaceMismatch("A fresh combat decision owner is required")
    publish=pages._publish
    records={}
    def wrapped(frame):
        nonlocal records
        before=pages._source
        aid=getattr(pages,"_last_action",None)
        result=publish(frame)
        v=frame.state.vector
        if (before is None or before.done or frame.done or not v[7] or frame.page!="DELEGATED"
                or before.page!="DELEGATED" or v[3:6]!=before.state.vector[3:6]
                or frame.engine_steps < before.engine_steps):
            records={}
            return result
        e=pages._backing
        raw=e._raw
        if (raw is None or raw is not e._source._current or pages._source is not frame
                or raw.engine_steps!=frame.engine_steps or raw.raw_base[993:1253]!=v[993:1253]):
            records={}
            return result
        if not any(v[i+4] and v[i+1]==0 for i in range(993,1253,52)):
            records={}
            return result
        w=base.r3.ordinary.observer().inspect(e._source._env)
        records=receipts(before.state.vector,v,aid,w,records)
        if frame.action_gaps or frame.policy_mask!=frame.supported_actions:return result
        validated=checked(frame,w,records,raw)
        if not validated:return result
        (dead,escaped),proofs=validated
        if not w["card_queue"] and not any(proof[0] for proof in proofs.values()):return result
        victims=set(dead+escaped)
        hand=w["input"]==2 and raw.hand_order.active and base.checked_bindings(frame,raw,e._source._env,victims,True)
        fixed=w["input"]==1 and not w["queue"] and base.checked_bindings(frame,raw,e._source._env,victims,False)
        modal=w["input"]==2 and not w["queue"] and previous.potion_offer(before,aid,frame,raw,e._source._backend)
        if not (hand or fixed or modal):return result
        # Do not broaden earlier deliberately partial menus except for covered deaths.
        if pages.phase!=base.r3.phase.UNKNOWN:
            if not any("curl" in proof[0] for proof in proofs.values()):return result
            bits=result.supported_actions
            mask=result.policy_mask
            gaps=result.action_gaps
        else:
            bits=frame.supported_actions
            gaps=(("additional_hand_replacement_unverified",) if hand and raw.hand_order.selected
                  else ("combat_offer_inventory_actions_unverified",) if modal and any(v[17:19]) else ())
            mask=None if gaps else frame.policy_mask
            pages.phase=base.r3.phase.CLEAR
        vals=list(result.state.vector)
        for j in dead:
            i=993+52*j
            flags,turn,amount=proofs[j]
            if "curl" in flags:
                vals[i+3]=0
                # Original attacks with multiple hits may consume Curl Up before the lethal hit.
                # Only retain the prior display for single-hit kills, as in the archived replay.
                if before.state.vector[i+1]>0 and aid is not None:
                    cid=e._source._backend.CARD_IDS[int(before.state.vector[1253+6*(aid%10)])-1] if 10<=aid<60 else ""
                    if cid in ("Dash","Predator","Strike_G"):vals[i+CURL]=amount
            if before.state.vector[i+1]==0 and turn!=v[902]:vals[i+10:i+52]=[0]*42
        pages._current=replace(result,state=replace(result.state,vector=tuple(vals)),supported_actions=bits,policy_mask=mask,action_gaps=gaps)
        return pages._current
    pages._publish=wrapped
    pages._last_deaths=True
    return owner
