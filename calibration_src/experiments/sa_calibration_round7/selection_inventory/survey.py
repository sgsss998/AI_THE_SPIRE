"""Identify which original hand-screen inputs and potion rights need independent verification."""
from concurrent.futures import ProcessPoolExecutor
from collections import Counter
from pathlib import Path
from .. import combat_targets_and_loot as old
from ..death_family.verify import step
from ..wall.verify import legal
from ..campaign import RUNS,write
from ..triage import rows
from ..hand_edges.session import controls
from ..shop_range.audit import POT

HERE=Path(__file__).resolve().parent
GAPS={"setup_optional_controls_outside_observed_scope","additional_hand_replacement_unverified","setup_potion_controls_unverified"}


def sample(game):
    e=old.make_engine();s=old.make_session(e);f=s.reset(game["seed"]);found=[]
    for i,action in enumerate(game["actions"]):
        if GAPS.intersection(f.action_gaps):
            raw=e._raw
            v=f.state.vector
            meta=raw.choice_metadata["selection"]
            found.append(dict(index=i,page=f.page,kind=next(g for g in f.action_gaps if g in GAPS),selected=int(v[28]),buttons=legal(f),
                task=meta["task_name"],physical_hand=len(raw.choice_metadata["choices"]),setup_bound=bool(controls(e,f,raw)),
                held=[POT[int(k)] if k else None for k in v[17:17+int(v[16])]],
                raw_bindings=[[b.policy_id,b.simulator_id,b.operation,b.choice_row] for b in raw.bindings],
                previous=game["actions"][max(0,i-2):i],next=action))
        f=step(s,f,action)
    return dict(seed=game["seed"],found=found)


def main():
    games=[r for _,r in rows(RUNS/"discovery-300-v34") if GAPS.intersection(r["action_gap_counts"])]
    with ProcessPoolExecutor(2) as pool:
        data=list(pool.map(sample,games))
    write(HERE/"SURVEY.json",data)
    print(Counter((x["kind"],tuple(x["held"]),x["setup_bound"],x["selected"]) for g in data for x in g["found"]))


if __name__=="__main__":
    main()
