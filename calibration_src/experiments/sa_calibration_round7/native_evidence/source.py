"""Check two original rules with the same raw game observations and real callback identities."""
from functools import lru_cache
from hashlib import sha256
from experiments.ordinary_reward_hooks193.audit import dump, RETAIL


@lru_cache(maxsize=1)
def rules():
    names=("monsters.exordium.Lagavulin","cards.curses.Doubt","monsters.AbstractMonster","monsters.exordium.Looter")
    code=dump(names)
    moves=code[names[0]]["getMove(I)V"]
    assert any("Lagavulin.isOut" in x for x in moves)
    assert any("AbstractMonster$Intent.SLEEP" in x for x in moves)
    trigger=code[names[1]]["triggerOnEndOfTurnForPlayingCard()V"]
    assert any("dontTriggerOnUseCard" in x for x in trigger) and any("CardQueueItem.<init>" in x for x in trigger)
    use=next(body for sig,body in code[names[1]].items() if sig.startswith("use("))
    assert any("WeakPower.<init>" in x for x in use)
    cleanup=code[names[2]]["updateDeathAnimation()V"]
    assert all(any(k in l for l in cleanup) for k in ("getDeltaTime","deathTimer","ArrayList.clear","isDead:Z"))
    death=code[names[3]]["die()V"]
    assert any("addStolenGoldToRewards" in ln for ln in death)
    return dict(original=RETAIL,**{k:sha256("\n".join(v).encode()).hexdigest() for k,v in
        (("lagavulin_get_move",moves),("doubt_end_turn",trigger),("doubt_use",use),("corpse_cleanup",cleanup),("looter_gold_on_death",death))})


def sleeping(issue,record,native):
    fields=issue.get("fields",{})
    if issue.get("kind")!="state" or set(fields)!={"all_living_monster_powers"}:return None
    snap=record[issue["phase"]]
    cb=snap["raw"]["game_state"].get("combat_state") or {}
    monsters=cb.get("monsters",[])
    cap=native["monsters"]
    if len(monsters)!=len(cap) or len(cap)!=1:return None
    m=monsters[0]; obj=cap[0]
    if (obj["class"]!="com.megacrit.cardcrawl.monsters.exordium.Lagavulin" or m["id"]!=obj["id"] or m["id"]!="Lagavulin"
            or obj["hp"]!=m["current_hp"] or not obj["hp"] or obj["is_dead"] or obj["is_dying"] or obj["escaped"]
            or (m["move_id"],m["intent"],obj["intent"])!=(5,"SLEEP","SLEEP") or not obj["intent_visible"]):
        return None
    src,sim=(fields["all_living_monster_powers"][k] for k in ("original","model"))
    powers=m["powers"]
    if not (len(src)==len(sim)==1 and len(powers)==len(obj["powers"])==1 and powers[0]["id"]=="Metallicize"
            and obj["powers"][0]["class"]=="com.megacrit.cardcrawl.powers.MetallicizePower"
            and src[0]=={"metallicize":powers[0]["amount"]} and obj["powers"][0]["amount"]==powers[0]["amount"]
            and sim[0]==dict(src[0],asleep=1)):
        return None
    return dict(index=issue["index"],phase=issue["phase"],original_object=m["id"],original_move=5,
        original_intent=m["intent"],model_sleep_flag=sim[0]["asleep"],original_powers=src[0])


def doubt(issue,record,following,callbacks):
    if (issue.get("kind")!="additional_native_cast_needs_binding" or len(issue["callbacks"])!=1
            or record["command"]!="end" or record["aid"]!=170 or following.get("public_action")!=170
            or following["status"]!="executed" or following.get("incidental_actions")):return None
    seq=issue["callbacks"][0]
    lo,hi=[record[k]["raw"]["capture_alignment"]["native_record_sequence"] for k in ("before","after")]
    d=callbacks.get(seq)
    if d is None or not lo<seq<=hi or sum(lo<n<=hi for n in callbacks)!=1:return None
    before,after=[record[k]["raw"]["game_state"] for k in ("before","after")]
    b=before.get("combat_state");a=after.get("combat_state")
    if not b or not a:return None
    hand=b["hand"];card=d["card"];pos=d["hand_position"]
    if (pos["status"]!="matched_by_object_identity" or pos["index_base"]!=0 or not 0<=pos["index"]<len(hand)
            or d["floor"]!=before["floor"] or d["act"]!=before["act"] or d["turn"]!=b["turn"]
            or b["turn"]+1!=a["turn"] or d["source"]!="AbstractPlayer.useCard" or not card["dont_trigger_on_use"]
            or card["is_in_autoplay"] or card["type"]!="CURSE" or card["target_type"]!="NONE"
            or d["target"]["status"]!="null_argument" or d["target"]["kind"]!="none"
            or card["id"]!="Doubt" or d["energy_on_use_argument"]!=0):
        return None
    oldcard=hand[pos["index"]]
    if (oldcard["uuid"]!=card["uuid"] or oldcard["id"]!="Doubt" or oldcard["is_playable"] or oldcard["cost"]!=-2
            or len([c for c in hand if c["uuid"]==card["uuid"]])!=1
            or following.get("after") or any(following["action_review"][k] for k in ("unbound","missing","unmatched_model_actions"))):
        return None
    after_weak=[z for z in a["player"]["powers"] if z["id"]=="Weakened"]
    if len(after_weak)!=1 or after_weak[0]["amount"]!=1:return None
    return dict(index=record["index"],callback=seq,uuid=card["uuid"],hand_position=pos["index"],
                source=d["source"],trigger="Doubt.triggerOnEndOfTurnForPlayingCard",next_turn_weak=1,extra_player_inputs=0)
