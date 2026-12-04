"""Replay persisted trajectories and compare published reward inventories to the original menu rules."""
from argparse import ArgumentParser
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import gzip
import json
from importlib import import_module
from pathlib import Path
from experiments.reward_mask_parity193.session import OUTSIDE
from experiments.sa_calibration_round6.reference import write
from ..grids.verify import step

HERE=Path(__file__).resolve().parent


def permissions(f):
    v=f.state.vector
    visible=[]
    for j in range(60):
        row=v[322+6*j:328+6*j]
        if row[0] and not row[4]:
            if row[0] not in (1,2,3,4,5,14,15):
                return None
            visible.append(110+j)
    rights=set(visible)|{171 if f.page=="COMBAT_REWARD" else 177}
    for i,potion in enumerate(v[17:17+int(v[16])]):
        if potion:
            rights.add(105+i)
            if potion in OUTSIDE:
                rights.add(70+i)
    return rights


def run(job):
    runtime,record=job
    mod=import_module(runtime)
    e=mod.make_engine();s=mod.make_session(e);f=s.reset(record["seed"],ascension=20,final_act=True)
    result=[]
    matched=0
    for j,a in enumerate(record["actions"]):
        if f.page in ("COMBAT_REWARD","CARD_REWARD") and (f.policy_mask is None or f.action_gaps):
            v=f.state.vector
            shown={i for i,x in enumerate(f.supported_actions) if x}
            expected=permissions(f)
            owner=e._inner.delegate._reward
            result.append(dict(index=j,page=f.page,floor=int(v[3]),room=int(v[8]),gaps=f.action_gaps,
                owner=type(owner).__module__+"."+type(owner).__name__,belt=v[17:17+int(v[16])],
                missing=sorted(expected-shown) if expected is not None else None,
                unexpected=sorted(shown-expected) if expected is not None else None))
        if not f.supported_actions[a]:
            break
        f=step(s,f,a)
        matched+=1
    return dict(seed=record["seed"],matched=matched,rows=result)


def main():
    p=ArgumentParser()
    p.add_argument("edition");p.add_argument("source");p.add_argument("filename")
    args=p.parse_args()
    source=HERE.parent/"runs"/args.source
    games=[r for file in sorted(source.glob("shard-*.gz")) for r in map(json.loads,gzip.open(file,"rt"))]
    with ProcessPoolExecutor(4) as pool:
        rows=list(pool.map(run,((args.edition,r) for r in games),chunksize=3))
    found=[x for g in rows for x in g["rows"]]
    result=dict(edition=args.edition,source=args.source,games=len(games),partial=len(found),
                owners=dict(Counter(r["owner"] for r in found)),cases=rows)
    write(HERE/args.filename,result)
    print(result["partial"],result["owners"])


if __name__=="__main__":
    main()
