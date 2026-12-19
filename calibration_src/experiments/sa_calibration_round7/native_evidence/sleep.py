"""Compare the encoded Lagavulin phase in both directions with the original monster's move."""
from importlib import import_module
from ..death_family.session import STATUS,MONSTERS
from ..background_native.review_original import advance

KINDS={(5,"SLEEP"):1,(4,"STUN"):0,(3,"ATTACK"):0,(1,"STRONG_DEBUFF"):0}


def observation(snap,captures,frame):
    game=snap["raw"]["game_state"];cb=game.get("combat_state") or {}
    actors=cb.get("monsters",[])
    if len(actors)!=1 or actors[0]["id"]!="Lagavulin" or actors[0]["current_hp"]<=0:return None
    m=actors[0];native=captures[snap["raw"]["capture_alignment"]["capture_id"]]["monsters"]
    if (game["screen_type"]=="GAME_OVER" or len(native)!=1 or native[0]["class"]!="com.megacrit.cardcrawl.monsters.exordium.Lagavulin"
            or native[0]["hp"]!=m["current_hp"] or native[0].get("intent")!=m.get("intent") or native[0]["is_dying"]
            or (m.get("move_id"),m.get("intent")) not in KINDS):return None
    expected=KINDS[m["move_id"],m["intent"]]
    v=frame.state.vector
    got=v[993+STATUS["ASLEEP"]] if v[993]==MONSTERS["LAGAVULIN"]+1 and v[7] else None
    return dict(capture=snap["raw"]["capture_alignment"]["capture_id"],move=m["move_id"],intent=m["intent"],
                expected=expected,encoded=got,matched=got==expected)


def compare(raw,records,captures):
    present=any(any(m["id"]=="Lagavulin" for m in (g[k]["raw"]["game_state"].get("combat_state") or {}).get("monsters",[]))
                for g in records for k in ("before","after"))
    if not present:return [],[]
    e=import_module(raw["edition"])
    session=e.make_session();f=session.reset(raw["seed"],ascension=20,final_act=True)
    results=[];problems=[];seen=set()
    for row,rec in zip(raw["rows"],records):
        if row["status"] not in ("executed","presentation_ack"):break
        for phase in ("before","after"):
            if phase=="after":f=advance(session,f,row)
            measured=observation(rec[phase],captures,f)
            if measured is None or measured["capture"] in seen:continue
            seen.add(measured["capture"])
            results.append(dict(index=row["index"],phase=phase,**measured))
            if not measured["matched"]:problems.append(dict(index=row["index"],phase=phase,kind="incorrect_lagavulin_sleep_flag",evidence=measured))
    return results,problems
