"""Try each remaining physical belt operation in a preserved grid, preview, or settled room."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import gzip
import json
from experiments.sa_calibration_round6.reference import read,sha,write
from .. import orb_cards
from ..grids.verify import step
from .survey import HERE


def branch(job):
    seed,line,page,action=job
    e=orb_cards.make_engine()
    s=orb_cards.make_session(e)
    f=s.reset(seed)
    for a in line:
        f=step(s,f,a)
    assert f.page==page
    v=f.state.vector
    if not(f.policy_mask==f.supported_actions and not f.action_gaps):
        return dict(seed=seed,index=len(line),page=page,action=action,checked=False,gaps=f.action_gaps)
    if action is not None:
        f=step(s,f,action)
        w=f.state.vector
        assert f.page==page and v[22:26]==w[22:26] and v[706:898]==w[706:898] and v[2683:2748]==w[2683:2748]
        if action>=105:
            slot=action-105
            assert w[:3]==v[:3] and w[17+slot]==0
        else:
            assert f.engine_steps>0 and (w[:2],w[17:22])!=(v[:2],v[17:22])
        if e._r7_picker.label=="REST" and page.endswith("GRID"):
            f=step(s,f,173)
            assert f.state.vector[6]==7 and f.state.vector[:3]==w[:3] and f.state.vector[17:22]==w[17:22]
        elif page.endswith("PREVIEW"):
            f=step(s,f,173)
            assert f.page.endswith("GRID") and v[706:898]==f.state.vector[706:898]
        elif page.endswith("LEAVE"):
            a=171 if e._r7_picker.label=="REST" else 110
            f=step(s,f,a)
            assert f.state.vector[6]==5 and f.state.vector[:3]==w[:3] and f.state.vector[17:22]==w[17:22]
    return dict(seed=seed,index=len(line),page=page,action=action,checked=True,after=f.page)


def main():
    old=read(HERE/"BASELINE.json")
    prior=read(HERE/"RESULT.json")
    from experiments.reward_mask_parity193.session import OUTSIDE
    base=HERE.parent/"runs/discovery-replay-v19"
    games={g["seed"]:g for name in old["shards"] for g in map(json.loads,gzip.open(base/name,"rt"))}
    old_points={(g["seed"],p["index"]):p for g in old["cases"] for p in g["points"]}
    jobs=[]
    for g in prior["cases"]:
        for x in g["points"]:
            if x["complete"]:
                continue
            q=old_points[g["seed"],x["index"]]
            actions=[105+j for j,p in enumerate(q["held"]) if p]+[70+j for j,p in enumerate(q["held"]) if p in OUTSIDE]
            jobs.extend((g["seed"],games[g["seed"]]["actions"][:x["index"]],x["phase"],a) for a in (actions or [None]))
    with ProcessPoolExecutor(3) as pool:
        rows=list(pool.map(branch,jobs,chunksize=2))
    good={(r["seed"],r["index"]) for r in rows if r["checked"]}
    write(HERE/"INVENTORY.json",dict(signature=orb_cards.interface_signature().state_sha256,earlier=sha(HERE/"RESULT.json"),
                                    complete_menus=len(good),commands=dict(Counter(r["action"] for r in rows if r["checked"])),cases=rows))
    print(len(good),"previously incomplete menus;",len(rows),"branches including unresolved cases")


if __name__=="__main__":
    main()
