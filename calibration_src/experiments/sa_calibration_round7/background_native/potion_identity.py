"""Resolve verified original potion names to their item IDs for cross-engine comparison."""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from . import hand_replay,adjudicate as prior,presentation_review
from .. import campaign

IDENTITIES={("FairyPotion","Fairy in a Bottle"):"Fairy Potion"}


def canonical(snap,counts):
    game=snap["raw"]["game_state"]
    def item(p):
        pair=p["id"],p["name"]
        if pair in IDENTITIES:
            counts[pair[0]]+=1
            return dict(p,name=IDENTITIES[pair])
        return p
    menu=game["screen_state"]
    updates={}
    if menu.get("rewards"):
        updates["rewards"]=[dict(r,potion=item(r["potion"])) if r["reward_type"]=="POTION" else r for r in menu["rewards"]]
    canonical_game=dict(game,potions=[item(p) for p in game["potions"]],screen_state=dict(menu,**updates))
    if game["screen_type"]=="SHOP_SCREEN" and "choice_list" not in game and "choose" not in snap["raw"]["available_commands"]:
        canonical_game["choice_list"]=[]
    return dict(snap,raw=dict(snap["raw"],game_state=canonical_game))


def compare(folder,edition):
    counts=Counter()
    def source(path,dev):
        rows,calls,meta=prior.check_original(path,dev)
        return [dict(row,before=canonical(row["before"],counts),after=canonical(row["after"],counts)) for row in rows],calls,meta
    method=_local_dependencies(hand_replay.adjudicate,check_original=source)
    report=method(folder,edition,False)
    report["canonical_potion_identity"]=dict(bound_occurrences=dict(counts),aliases=[list(k)+[v] for k,v in IDENTITIES.items()],
        policy="Original IDs, physical slots and order retained. Compared spelling comes from this same original item.")
    return report


def run(dest,edition):
    root=dest/"recording";name=edition.split(".")[-1]
    folder=dest/"replays"/name
    folder.mkdir(parents=True,exist_ok=True)
    report=compare(root,edition)
    campaign.write(folder/"COMPARISON.json",report)
    review=_local_dependencies(presentation_review.classify,
        read=lambda path:report if path.name=="COMPARISON.json" else prior.read(path))
    # classify also hashes the exact comparison it reads. The original raw journal remains the sole launch.
    def journal(path):
        if path.name!="ACTIONS.jsonl":raise ValueError("Unexpected native artifact")
        return prior.rows(root/path.name)
    diff=_local_dependencies(review,rows=journal)(folder)
    campaign.write(folder/"DIFFERENCES.json",diff)
    print(diff["paired"],diff["original_inputs"],diff["first_field_or_action_difference"],flush=True)

if __name__=="__main__":
    cli=ArgumentParser(description=__doc__);cli.add_argument("dest",type=Path);cli.add_argument("edition")
    a=cli.parse_args();run(a.dest,a.edition)
