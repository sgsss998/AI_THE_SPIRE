"""Classify old grid warnings by origin, phase, and the actual potion inventory."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import gzip
import json
from pathlib import Path
from experiments.sa_calibration_round6.reference import write, sha
from .. import physical_draw_and_shop
from ..grids.verify import step

HERE = Path(__file__).resolve().parent
GAPS = {"native_grid_result_optional_controls_unverified", "native_grid_cancel_potions_and_other_optional_controls_unverified",
        "remaining_grid_potion_or_rest_cancel"}


def run(game):
    engine = physical_draw_and_shop.make_engine()
    session = physical_draw_and_shop.make_session(engine)
    f = session.reset(game["seed"])
    points = []
    for j, action in enumerate(game["actions"]):
        if GAPS.intersection(f.action_gaps):
            w = f.state.vector
            inner = engine._inner
            page = getattr(inner, "_page", None)
            points.append(dict(index=j, public=f.page, screen=int(w[6]), room=int(w[8]), event=int(w[9]),
                floor=int(w[3]), task=int(w[26]), held=w[17:17+int(w[16])],
                source=getattr(page,"source_kind",None), result=getattr(inner,"_result_action",None),
                legal=[i for i,x in enumerate(f.supported_actions) if x],gaps=f.action_gaps))
        if not f.supported_actions[action]:
            break
        f = step(session,f,action)
    return dict(seed=game["seed"],points=points)


def main():
    source = HERE.parent/"runs/discovery-replay-v19"
    files = sorted(source.glob("shard-*.gz"))[:3]
    games = [r for p in files for r in map(json.loads,gzip.open(p,"rt")) if GAPS.intersection(r["action_gap_counts"])]
    with ProcessPoolExecutor(2) as pool:
        cases=list(pool.map(run, games, chunksize=2))
    points = [q for x in cases for q in x["points"]]
    write(HERE/"BASELINE.json",dict(shards={p.name:sha(p) for p in files},cases=cases))
    print(Counter((q["public"],q["screen"],q["event"],q["room"],q["source"],q["task"],bool(any(q["held"]))) for q in points))


if __name__=="__main__":
    main()
