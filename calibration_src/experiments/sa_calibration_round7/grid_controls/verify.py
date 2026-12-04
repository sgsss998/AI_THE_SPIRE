"""Reopen each recorded grid, undo the physical preview, and compare the unchanged deck and choices."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import gzip
import json
from experiments.sa_calibration_round6.reference import read,write,sha
from .. import grid_and_treasure as edition
from ..grids.verify import step
from .survey import HERE


def buttons(frame):
    return [j for j,b in enumerate(frame.supported_actions) if b]


def one(job):
    game,marks=job
    engine=edition.make_engine()
    s=edition.make_session(engine)
    f=s.reset(game["seed"])
    points=[]
    for idx,a in enumerate(game["actions"]):
        old=marks.get(idx)
        if old and f.page==old["public"]:
            v=f.state.vector
            exact=f.policy_mask==f.supported_actions and not f.action_gaps
            outcome=None
            if f.page=="GRID_CONFIRM" and exact and 173 in buttons(f):
                selected=next(j for j in range(60) if v[325+6*j])
                undo=step(s,f,173)
                assert undo.page=="GRID" and undo.state.vector[28]==0 and undo.state.vector[706:898]==v[706:898]
                f=step(s,undo,110+selected)
                assert f.state.vector==v and f.engine_steps==undo.engine_steps
                outcome="cancel_and_reselect"
            elif f.page=="PERMANENT_CARD_GRID" and exact and 173 in buttons(f):
                back=step(s,f,173)
                assert back.state.vector[6]==7 and back.state.vector[706:898]==v[706:898]
                f=step(s,back,111)
                assert f.page==old["public"] and f.state.vector==v
                outcome="return_and_smith_again"
            elif exact and f.page=="GRID_RESULT":
                assert len(buttons(f))==1
                outcome="exit"
            points.append(dict(index=idx,phase=f.page,origin=old["source"],complete=exact,checked=outcome,
                               unchanged_deck=bool(outcome),remaining_gaps=f.action_gaps))
        if not f.supported_actions[a]:
            break
        f=step(s,f,a)
    return dict(seed=game["seed"],points=points)


def main():
    old=read(HERE/"BASELINE.json")
    folder=HERE.parent/"runs/discovery-replay-v19"
    games={g["seed"]:g for file in old["shards"] for g in map(json.loads,gzip.open(folder/file,"rt"))}
    assert all(sha(folder/name)==h for name,h in old["shards"].items())
    with ProcessPoolExecutor(3) as pool:
        cases=list(pool.map(one,((games[r["seed"]],{x["index"]:x for x in r["points"]}) for r in old["cases"]),chunksize=2))
    points=[p for c in cases for p in c["points"]]
    summary=dict(previous=sum(len(r["points"]) for r in old["cases"]),matched=len(points),complete=sum(x["complete"] for x in points),
                 supplemental=dict(Counter(x["checked"] for x in points if x["checked"])))
    write(HERE/"RESULT.json",dict(signature=edition.interface_signature().state_sha256,original=sha(HERE/"ORIGINAL.json"),
                                  discovery=sha(HERE/"BASELINE.json"),summary=summary,cases=cases))
    print(summary)


if __name__=="__main__":
    main()
