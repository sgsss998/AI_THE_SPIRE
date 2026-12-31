"""Separate raw differences from checked original equivalents. Preserve both in every report."""
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
from .. import campaign
from ..background_native import adjudicate as stock,review_original
from ..seven_runner import native as raw_comparator
from . import source,sleep as sleepcheck

# Both the identity of a dead creature and the residual powers are significant.
# These creatures have no revival; every other death remains an ordinary comparison.
RESIDUE={"SpikeSlime_S":{"weakened"}, "Looter":{"poison","thievery"}}


def corpse_safe(item,report,records):
    # Find the next actual command after this particular native capture. The same
    # capture appears both after one command and before the next in the journal.
    idx=item["index"]-1+(item["phase"]=="after")
    if idx>=len(report["rows"]):return False
    row=report["rows"][idx];rec=records[idx]
    if (row["status"]!="executed" or row["after"] or any(row["action_review"][k] for k in
            ("missing","unbound","unmatched_model_actions"))):return False
    before=rec["before"]["raw"]["game_state"];after=rec["after"]["raw"]["game_state"]
    monsters=(before.get("combat_state") or {}).get("monsters",[])
    next_monsters=(after.get("combat_state") or {}).get("monsters",[])
    if not item["actors"] or before["floor"]!=after["floor"]:return False
    for actor in item["actors"]:
        name=actor["id"]
        if name not in RESIDUE or actor["hp"] or not actor["dying"]:return False
        # Opponents of the same species need their own physical row.
        positions=[i for i,m in enumerate(monsters) if m["id"]==name and not m["current_hp"]
            and {p["id"].lower():p["amount"] for p in m["powers"]}==actor["native"]]
        if len(positions)!=1 or len(next_monsters)!=len(monsters):return False
        i=positions[0];m=monsters[i];n=next_monsters[i]
        if m["half_dead"] or n["id"]!=name or n["current_hp"] or n["half_dead"] or n["powers"]:return False
        native,model=actor["native"],actor["model"]
        if actor["dead"]:
            if name!="Looter" or native or set(model)!={"poison","thievery"} or model["thievery"]!=20 or model["poison"]<=0:return False
        elif name!="SpikeSlime_S" or model or set(native)!={"weakened"} or native["weakened"]<=0:return False
    return True


def pages(report,journal,acknowledged):
    before={r["index"] for r in acknowledged}
    allowed={(i,"before") for i in before}|{(i-1,"after") for i in before if i>1}
    issues=[]
    for i,row in enumerate(report["rows"]):
        if not (row["status"]=="executed" and row["public_action"]==171 and row["command"]=="proceed"
                and not row.get("after") and row["offered"]==row["retail_legal"]==[171]
                and all(not row["action_review"][k] for k in ("unbound","missing","unmatched_model_actions"))):
            continue
        b,a=[journal[i][k]["raw"]["game_state"] for k in ("before","after")]
        if (b["screen_type"]=="CHEST" and b["screen_state"].get("chest_type")=="BossChest"
                and b["screen_state"].get("chest_open") is True and a["act"]==b["act"]+1 and a["screen_type"]=="MAP"):
            allowed.add((i+1,"before"))
            if i and journal[i-1]["after"]["raw_hash"]==journal[i]["before"]["raw_hash"]:allowed.add((i,"after"))
    for row in report["rows"]:
        for phase in ("before","after"):
            diff=row.get(phase,{})
            if "page" in diff and (row["index"],phase) not in allowed:
                issues.append(dict(index=row["index"],phase=phase,kind="unverified_page_equivalence",difference=diff["page"]))
    return issues


def adjudicate(folder,edition,dev=False):
    raw=raw_comparator.adjudicate(folder,edition,dev)
    # Preserve evidence in the user's recording directory only when the final report is explicitly saved.
    with TemporaryDirectory() as tmp:
        target=Path(tmp)
        campaign.write(target/"COMPARISON.json",raw)
        review=review_original.run(folder,target)
    data=stock.rows(folder/"ACTIONS.jsonl")
    log=stock.rows(folder/next(iter(stock.read(folder/"RESULT.json")["native_logs"])))
    captures={r["data"]["capture_id"]:r["data"]["pre"] for r in log if r["kind"]=="native_capture"}
    callbacks={r["seq"]:r["data"] for r in log if r["kind"]=="native_card_invoked"}
    remaining=[];phase=[];trigger=[];corpses=[]
    for issue in review["remaining_findings"]:
        idx=issue["index"]-1
        if not 0<=idx<len(raw["rows"]):
            remaining.append(issue);continue
        rec=data[idx]
        s=rec[issue.get("phase","before")]["raw"]
        sleep=source.sleeping(issue,rec,captures[s["capture_alignment"]["capture_id"]])
        auto=source.doubt(issue,rec,raw["rows"][idx],callbacks)
        if sleep:phase.append(sleep)
        elif auto:trigger.append(auto)
        else:remaining.append(issue)
    for item in review["exact_numeric_differences"]:
        if "actors" not in item:continue
        if corpse_safe(item,raw,data):corpses.append(item)
        else:remaining.append(dict(index=item["index"],phase=item["phase"],kind="uncertain_corpse_powers",evidence=item))
    phases,phase_errors=sleepcheck.compare(raw,data,captures)
    remaining.extend(phase_errors)
    remaining.extend(pages(raw,data,review["acknowledgements"]))
    if not raw["naturally_replayed"] or raw["checked_original_inputs"]!=raw["original_inputs"]:
        remaining.append(dict(index=raw["checked_original_inputs"]+1,kind="incomplete_original_replay"))
    remaining.sort(key=lambda r:r["index"])
    return dict(raw,raw_passing_in_measured_scope=raw["passing_in_measured_scope"],raw_first_problem=raw["first_problem"],
        raw_findings=raw["unbound_or_different"],raw_exact_differences=review["exact_numeric_differences"],
        acknowledged_only=review["acknowledgements"],original_sleep_state=phase,automatic_end_of_turn=trigger,
        reviewed_corpse_display=corpses,sleep_flag_comparisons=phases,original_rules=source.rules(),unbound_or_different=remaining,
        first_problem=remaining[0] if remaining else None,passing_in_measured_scope=not remaining,
        comparison_revision="physical-original-objects-and-automatic-curse-v1")


def run(folder,edition,destination):
    destination.mkdir(parents=True,exist_ok=True)
    report=adjudicate(folder,edition)
    campaign.write(destination/"COMPARISON.json",report)
    keys=("edition","seed","original_inputs","checked_original_inputs","field_group_checks","naturally_replayed","first_problem",
          "passing_in_measured_scope","original_sleep_state","automatic_end_of_turn","reviewed_corpse_display","acknowledged_only")
    summary={k:report[k] for k in keys}
    summary["raw_difference_types"]=dict(Counter(r["kind"] for r in report["raw_findings"]))
    campaign.write(destination/"REVIEW.json",summary)
    print(summary["seed"],report["original_inputs"],report["first_problem"],flush=True)


if __name__=="__main__":
    from argparse import ArgumentParser
    cli=ArgumentParser(description=__doc__);cli.add_argument("folder",type=Path);cli.add_argument("edition");cli.add_argument("destination",type=Path)
    a=cli.parse_args();run(a.folder,a.edition,a.destination)
