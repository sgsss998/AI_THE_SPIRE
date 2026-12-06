"""Keep exact numeric differences and independently classify before-map acknowledgements."""
from argparse import ArgumentParser
from importlib import import_module
from pathlib import Path
from hashlib import sha256
from . import adjudicate as original,presentation_review as presentation
from ..campaign import write
from ..wall.verify import step,legal
from experiments.ordinary_reward_hooks193.audit import dump,RETAIL


def advance(session,frame,row):
    if row["status"]=="executed":
        frame=step(session,frame,row["public_action"])
    for _,a in row.get("incidental_actions",[]):
        frame=step(session,frame,a)
    return frame


def check_discards(module,seed,rows,allowed):
    outcomes=[]
    for a in allowed:
        s=module.make_session();f=s.reset(seed,ascension=20,final_act=True)
        for row in rows:
            f=advance(s,f,row)
        j=a-105;v=f.state.vector
        if not 0<=j<5 or not v[17+j] or a not in legal(f):
            raise ValueError("Discard not available on the equivalent map")
        after=step(s,f,a);w=after.state.vector
        if w[:17]!=v[:17] or w[17:22]!=v[17:17+j]+(0,)+v[18+j:22] or w[22:898]!=v[22:898]:
            raise ValueError("Discard changed the map or another asset")
        outcomes.append(dict(action=a,slot=j,before=int(v[17+j]),after=int(w[17+j])))
    return outcomes


def run(recording,folder):
    report=original.read(folder/"COMPARISON.json");data=original.rows(recording/"ACTIONS.jsonl")
    checked_rows=report["rows"];module=import_module(report["edition"])
    acks=[]
    for j,r in enumerate(checked_rows[:-1]):
        if r["status"]!="presentation_ack":continue
        rec=data[j];following=checked_rows[j+1]
        g,h=[rec[k]["raw"]["game_state"] for k in ("before","after")]
        slots={105+i for i,p in enumerate(g["potions"]) if p["can_discard"]}
        if (h["screen_type"]!="MAP" or g["screen_type"] not in ("EVENT","REST")
                or rec["command"] not in ("proceed","choose 0") or g.get("choice_list",[]) not in ([],["leave"])
                or set(rec["legal"])!=slots|{rec["aid"]} or any(p["can_use"] for p in g["potions"])
                or presentation.stable(g)!=presentation.stable(h) or rec["after"]["raw_hash"]!=data[j+1]["before"]["raw_hash"]
                or set(r["before"])!={"page"} or r["after"] or following["before"] or following["offered"]!=r["offered"]
                or any(following["action_review"][k] for k in ("unbound","missing","unmatched_model_actions"))):
            continue
        receipts=check_discards(module,report["seed"],checked_rows[:j],sorted(slots))
        acks.append(dict(index=r["index"],original_command=rec["command"],potion_slots=receipts,next_decisions=r["offered"]))
    before_maps={a["index"] for a in acks}
    unmapped=[r for r in report["unbound_or_different"] if not(r["index"] in before_maps and r["kind"] in ("unbound","unmatched_model_actions"))]
    # The unmodified original reliably tells us whether death cleanup has actually happened.
    journal=original.rows(recording/next(iter(original.read(recording/"RESULT.json")["native_logs"])))
    captures={r["data"]["capture_id"]:r["data"]["pre"] for r in journal if r["kind"]=="native_capture"}
    code=dump(("monsters.AbstractMonster",))["monsters.AbstractMonster"]["updateDeathAnimation()V"]
    text="\n".join(code)
    if not all(k in text for k in ("getDeltaTime","deathTimer","isDead:Z","ArrayList.clear")):
        raise ValueError("The installed game's death cleanup has different semantics")
    corpse=[];remaining=[]
    for issue in unmapped:
        if issue["kind"]!="state" or set(issue["fields"])!={"corpse_powers"}:
            remaining.append(issue);continue
        obs=data[issue["index"]-1][issue["phase"]]
        g=obs["raw"]["game_state"];cap=captures[obs["raw"]["capture_alignment"]["capture_id"]]
        actors=[a for a in cap["monsters"] if a["hp"]<=0]
        if any(a["half_dead"] or a["escaped"] or not a["is_dying"] for a in actors):
            remaining.append(issue);continue
        native,model=(issue["fields"]["corpse_powers"][k] for k in ("original","model"))
        if len(native)!=len(model) or len(native)!=len(actors):
            remaining.append(issue);continue
        affected=[]
        for i,(a,b) in enumerate(zip(native,model)):
            if a==b:continue
            affected.append(dict(id=actors[i]["id"],hp=actors[i]["hp"],dying=actors[i]["is_dying"],
                dead=actors[i]["is_dead"],native=a,model=b))
        corpse.append(dict(index=issue["index"],phase=issue["phase"],floor=g["floor"],actors=affected))
    summary=dict(edition=report["edition"],seed=report["seed"],natural=report["naturally_replayed"],
        original_inputs=report["original_inputs"],paired=report["checked_original_inputs"],field_groups=report["field_group_checks"],
        mechanisms={name:len(info["officially_replayed_indices"]) for name,info in report["mechanisms"].items()},
        exact_numeric_differences=corpse+[r for r in remaining if r["kind"]=="state"],acknowledgements=acks,
        remaining_findings=remaining,all_exact_values_match=not corpse and not remaining,
        cleanup=dict(retail_game_sha256=RETAIL,method="AbstractMonster.updateDeathAnimation",sha256=sha256(text.encode()).hexdigest()))
    write(folder/"REVIEW.json",summary)
    return summary

if __name__=="__main__":
    p=ArgumentParser(description=__doc__);p.add_argument("recording",type=Path);p.add_argument("comparison",type=Path)
    a=p.parse_args();r=run(a.recording,a.comparison)
    print(r["paired"],r["original_inputs"],len(r["acknowledgements"]),len(r["exact_numeric_differences"]),len(r["remaining_findings"]))
