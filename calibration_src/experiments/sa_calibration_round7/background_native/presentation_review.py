"""Check a form-only acknowledgement against the following native map and its unchanged inventory."""
from collections import Counter
from pathlib import Path
from .adjudicate import read, rows

def stable(g):
    return {k:g.get(k) for k in ("current_hp","max_hp","gold","floor","act","deck","relics","potions","seed","class","ascension_level")}


def discard_on_either_screen(record, before, row, following):
    """A verified final Leave can share the same discard actions as its map."""
    if (before['screen_type'] != 'EVENT' or record['command'] != 'choose 0'
            or following['action_review'].get('map_return_scope') != 'map_return_to_completed_event'
            or any(p.get('can_use') for p in before['potions'])):
        return False
    old, new = (entry['action_review'].get('independent_visible_menu', {}).get('original', {})
                for entry in (row, following))
    if not all(e.get('complete_screen') and not e.get('gaps') for e in (old, new)):
        return False
    expected = [(i, p['id']) for i, p in enumerate(before['potions']) if p.get('can_discard')]
    discards = [[(a['slot'], a['object_id']) for a in e['actions'] if a['type'] == 'potion_discard']
                for e in (old, new)]
    discard_ids = {105 + slot for slot, _ in expected}
    return (bool(expected) and discards == [expected, expected]
            and set(record['legal']) == discard_ids | {record['aid']}
            and discard_ids <= set(row['offered']))


def acknowledgements(journal,replay_rows):
    by_index={r["index"]:r for r in replay_rows}
    acks=[]
    for rec in journal:
        i=rec["index"]; row=by_index.get(i)
        if not row or row["status"]!="presentation_ack" or i==len(journal):
            continue
        before,after=(rec[k]["raw"]["game_state"] for k in ("before","after"))
        nxt=by_index.get(i+1)
        if not nxt:continue
        sole_exit = rec["legal"] == [rec["aid"]] and not any(
            p.get("can_use") or p.get("can_discard") for p in before["potions"])
        if (after["screen_type"]!="MAP" or before["screen_type"] not in ("REST","EVENT") or stable(before)!=stable(after)
                or not (sole_exit or discard_on_either_screen(rec,before,row,nxt))
                or (rec["command"],before.get("choice_list",[])) not in (("proceed",[]),("choose 0",["leave"]))
                or set(row.get("before",{}))!={"page"} or row.get("after")!={} or nxt.get("before")!={}
                or nxt["action_review"]["unbound"] or nxt["action_review"]["missing"] or nxt["action_review"]["unmatched_model_actions"]
                or nxt["offered"]!=row["offered"] or rec["after"]["raw_hash"]!=journal[i]["before"]["raw_hash"]):
            continue
        acks.append(i)
    return acks


def classify(folder):
    report=read(folder/"COMPARISON.json")
    journal=rows(folder/"ACTIONS.jsonl")
    acks=acknowledgements(journal,report["rows"])
    issues=[issue for issue in report["unbound_or_different"] if not
        (issue["index"] in acks and issue["kind"] in ("unbound","unmatched_model_actions"))]
    first=issues[0] if issues else None
    return dict(seed=report["seed"],original_inputs=len(journal),paired=report["checked_original_inputs"],
        executed=sum(r["status"]=="executed" for r in report["rows"]),presentation_ack_indices=acks,
        substantive_findings=issues,first_field_or_action_difference=first,
        field_group_checks=report["field_group_checks"],naturally_replayed=report["naturally_replayed"],
        mechanisms={key:len(m["officially_replayed_indices"]) for key,m in report["mechanisms"].items()},
        passed=report["naturally_replayed"] and not issues,comparison_digest=__import__("hashlib").sha256((folder/"COMPARISON.json").read_bytes()).hexdigest())
