"""Record an explicitly retired, blank-seed Silent A20 original before acceptance freezes."""
from argparse import ArgumentParser
from pathlib import Path
import time
from uuid import uuid4
from importlib import import_module

from ..acceptance.inventory import inventory
from . import adjudicate, collect_fresh as collect
from .offscreen_probe import HERE, digest


def run(edition,name,*,menu_observer=False):
    if not name.isalnum():
        raise ValueError("The development recording needs a new alphanumeric name")
    parent=HERE/"development"/name
    parent.mkdir(parents=True,exist_ok=False)
    prior=parent/"prior-seeds.json"
    collect.write_json(prior,sorted(inventory()["seeds_u64"]))
    pointer=parent/"development-edition.json"
    signature=import_module(edition).interface_signature().metadata()
    collect.write_json(pointer,dict(purpose="development-only",edition=edition,interface=signature))
    dest=parent/"recording"
    dest.mkdir()
    info=dict(freeze=str(pointer),freeze_sha256=digest(pointer),seed_inventory=str(prior),
        seed_inventory_sha256=digest(prior),seed_argument=None,begun=time.time(),launch_id=str(uuid4()),
        purpose="pre-freeze development; permanently retire this seed",
        renderer=dict(pixel_divisor=4,raster_every=60,fixed_clock_hz=60))
    if menu_observer:
        info['original_menu_observer']=True
    collect.write_json(dest/"START_INPUT.json",info)
    collect.worker(dest)
    report=adjudicate.adjudicate(dest,edition,False)
    report["experiment_purpose"]="pre-freeze development"
    collect.write_json(dest/"COMPARISON.json",report)
    end=collect.json.loads((dest/"RESULT.json").read_text())["terminal"]["raw"]["game_state"]
    summary=dict(edition=edition,seed=report["seed"],generated_by_original=True,
        original_seed_set=adjudicate.read(dest/"AUTOSAVE_SEED.json")["seed_set"],
        floor=end["floor"],hp=end["current_hp"],gold=end["gold"],native_steps=report["original_inputs"],
        paired=report["checked_original_inputs"],field_checks=report["field_group_checks"],
        first_difference=report["first_problem"],passed=report["passing_in_measured_scope"],
        comparison_sha256=digest(dest/"COMPARISON.json"),trace_sha256=report["journal_sha256"],
        official_holdout=False)
    collect.write_json(parent/"REPORT.json",summary)
    return summary

if __name__=="__main__":
    cmd=ArgumentParser(description=__doc__)
    cmd.add_argument("name")
    cmd.add_argument("--edition",required=True)
    cmd.add_argument("--menu-observer",action="store_true")
    args=cmd.parse_args()
    print(run(args.edition,args.name,menu_observer=args.menu_observer),flush=True)
