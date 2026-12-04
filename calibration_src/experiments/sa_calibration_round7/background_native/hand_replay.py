"""Recompare a sealed original with native physical potion slots during hand selection."""
from argparse import ArgumentParser
from pathlib import Path
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from . import adjudicate as prior,presentation_review


def hand_actions(snap,capture):
    raw=snap["raw"]
    game=raw["game_state"]
    if game["screen_type"]!="HAND_SELECT":
        return None
    rule=capture["independent_legal_actions"]
    reported=rule["semantic_actions"]
    extras=[item for item in reported if item["type"].startswith("potion_")]
    cards=dict(rule,semantic_actions=[item for item in reported if item not in extras])
    buttons=set(prior.native_hand_actions(snap,dict(capture,independent_legal_actions=cards)))
    potions=set()
    for slot,(bridge,native) in enumerate(zip(game["potions"],capture["potions"],strict=True)):
        pid=bridge["id"]
        if pid!=native["id"] or slot>=5 or native["slot"] not in ((slot,-1) if pid=="Potion Slot" else (slot,)):
            raise ValueError("Potions differ between the two original captures")
        if pid=="Potion Slot" or "potion" not in raw["available_commands"]:
            continue
        if bridge["can_discard"]:
            potions.add(("potion_discard",slot,pid))
            buttons.add(105+slot)
        if bridge["can_use"]:
            if native["target_required"]:
                raise ValueError("Original hand-picker potion needs a verified monster-row binding")
            potions.add(("potion_use",slot,pid))
            buttons.add(70+slot)
    declared={(v["type"],v["potion_index"],v["object_id"]) for v in extras}
    required={v for v in potions if v[0] not in rule["unknown_domains"]}
    if declared!=required:
        raise ValueError("Original potion menus disagree on an independently reviewed action")
    return sorted(buttons)


adjudicate=_local_dependencies(prior.adjudicate,native_hand_actions=hand_actions)


def run(dest,edition):
    root=dest/"recording"
    if prior.read(dest/"development-edition.json")["purpose"]!="development-only":
        raise ValueError("Expected a retired development sample")
    report=adjudicate(root,edition,False)
    prior.write_json(root/"COMPARISON.json",report)
    review=presentation_review.classify(root)
    prior.write_json(dest/"DIFFERENCES.json",review)
    g=prior.read(root/"RESULT.json")["terminal"]["raw"]["game_state"]
    info=dict(edition=edition,seed=report["seed"],generated_by_original=True,
        original_seed_set=prior.read(root/"AUTOSAVE_SEED.json")["seed_set"],floor=g["floor"],hp=g["current_hp"],
        gold=g["gold"],native_steps=report["original_inputs"],paired=report["checked_original_inputs"],
        field_checks=report["field_group_checks"],first_difference=review["first_field_or_action_difference"],
        passed=review["passed"],comparison_sha256=prior.digest(root/"COMPARISON.json"),
        trace_sha256=report["journal_sha256"],official_holdout=False)
    prior.write_json(dest/"REPORT.json",info)
    return info


if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("dest",type=Path)
    parser.add_argument("edition")
    args=parser.parse_args()
    print(run(args.dest,args.edition),flush=True)
