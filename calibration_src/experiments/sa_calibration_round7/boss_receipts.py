"""Replay two archived continuous retail runs against an explicitly signed candidate."""
import argparse
from importlib import import_module
from pathlib import Path

from experiments.sa_calibration_round2.boss.verify_opening import CASES
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from experiments.sa_calibration_round3.death.split import split_markers
from experiments.sa_calibration_round5.reference import write
from .combat_edges.boss_purse import audit,routes
from .combat_edges.guardian.verify import levels

HERE=Path(__file__).resolve().parent


def decoded(game,frame,engine):
    native,model=audit.resolve(game,frame,engine)
    if "all_living_monster_powers" in model:
        markers=split_markers(frame.state.vector)
        live=[j for j,m in enumerate(game["combat_state"]["monsters"]) if m["current_hp"]>0 and not m.get("is_gone")]
        groups=model["all_living_monster_powers"]
        if len(live)==len(groups):
            for j,powers in zip(live,groups,strict=True):
                if j<len(markers) and markers[j]:
                    powers["split"]=-1
    return native,model


def run(edition, index):
    runtime=import_module(edition)
    route=routes.run(runtime,CASES[index])
    audit_rows=audit.audit(runtime,route,CASES[index])
    folder=HERE/"retail"/route["signature"]/("guardian" if index==0 else "slime-boss")
    write(folder/"ROUTE.json",route)
    write(folder/"AUDIT.json",audit_rows)
    normalized=_local_dependencies(audit.audit,resolve=decoded)(runtime,route,CASES[index])
    write(folder/"DECODED.json",normalized)
    groups=levels(audit_rows)
    summary=dict(seed=route["seed"],edition=edition,signature=route["signature"],matched_inputs=len(route["actions"]),
                 original_extra_confirmations=len(route["confirmation_bridges"]),boss_inputs=len(route["boss_actions"]),
                 termination=route["terminal"],stop=route["stop"],original_frames=audit_rows["frames"],
                 checks=audit_rows["compared"],unequal=audit_rows["differences"],groups=groups,
                 decoded_unequal=normalized["differences"],decoded_groups=levels(normalized))
    write(folder/"RESULT.json",summary)
    print(route["seed"],summary["matched_inputs"],summary["boss_inputs"],summary["checks"],summary["unequal"],route["stop"],flush=True)
    assert route["terminal"] and route["terminal"]["matched"] and not route["stop"]


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("edition")
    parser.add_argument("case",choices=(0,1),type=int)
    args=parser.parse_args()
    run(args.edition,args.case)
