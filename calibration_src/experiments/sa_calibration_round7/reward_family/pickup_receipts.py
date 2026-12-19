"""Exercise complete old public traces, including declining freely claimable treasure."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import gzip
import json
from pathlib import Path
from experiments.sa_calibration_round6.reference import sha, write
from .. import linked_treasures as baseline, ordinary_relic_rewards as candidate
from ..event_results.session import deck, relics
from ..grids.verify import step

HERE = Path(__file__).resolve().parent


def sources():
    r = HERE.parent
    folders = (r/"runs/discovery-300-v17",r/"regression"/baseline.interface_signature().state_sha256)
    for folder in folders:
        for f in sorted(folder.glob("*.gz")):
            with gzip.open(f,"rt") as s:
                for row in map(json.loads,s):
                    if row["page"]=="REWARD_UNVERIFIED":
                        yield folder.name,row


def reach(row):
    e=candidate.make_engine()
    s=candidate.make_session(e)
    frame=s.reset(row["seed"],ascension=20,final_act=True)
    for i,a in enumerate(row["actions"]):
        if not frame.supported_actions[a]:
            return s,frame,i
        frame=step(s,frame,a)
    return s,frame,len(row["actions"])


def options(f):
    return {int(f.state.vector[322+6*(a-110)]):a for a in range(110,170) if f.supported_actions[a]}


def check(job):
    folder,r=job
    s,initial,index=reach(r)
    case=dict(seed=r["seed"],cohort=folder,old_length=len(r["actions"]),matched=index,
              page=initial.page,room=int(initial.state.vector[8]),branches=[])
    if index!=len(r["actions"]) or initial.page!="COMBAT_REWARD":
        return case
    visible=options(initial)
    for kind in (0,*visible):
        if kind==0:
            fs,f=s,initial
        else:
            fs,f,idx=reach(r)
            assert idx==index and f.state.vector==initial.state.vector
        v=f.state.vector
        if kind:
            a=options(f)[kind]
            row=v[322+6*(a-110):328+6*(a-110)]
            f=step(fs,f,a)
            if kind==15:
                assert f.page=="CARD_REWARD"
                a=options(f)[1]
                card=f.state.vector[322+6*(a-110):325+6*(a-110)]
                f=step(fs,f,a)
                assert deck(f.state.vector)==deck(v)+(tuple(card[1:]),)
            if kind==2:
                assert relics(f.state.vector)[:-1]==relics(v) and relics(f.state.vector)[-1][0]==row[1]
                if 5 in visible:
                    assert f.state.vector[14]==v[14] and not {2,5} & options(f).keys()
            if kind==5:
                assert f.state.vector[14]==1 and relics(f.state.vector)==relics(v) and not {2,5} & options(f).keys()
            if kind==4:
                assert f.state.vector[2]==v[2]+row[1]
            if kind==3 and any(v[17+j]==0 for j in range(int(v[16]))):
                slot=next(j for j in range(int(v[16])) if v[17+j]==0)
                assert f.state.vector[17+slot]==row[1]
        f=step(fs,f,171)
        assert f.state.vector[6]==5
        if not kind:
            assert f.state.vector[:3]==v[:3] and relics(f.state.vector)==relics(v) and deck(f.state.vector)==deck(v)
        case["branches"].append(dict(choice_kind=kind,final_hp=int(f.state.vector[0]),gold=int(f.state.vector[2]),
                                     relics=relics(f.state.vector),deck_size=int(f.state.vector[22]),map=True))
    return case


def main():
    jobs=list(sources())
    with ProcessPoolExecutor(4) as pool:
        cases=list(pool.map(check,jobs,chunksize=1))
    result=dict(signature=candidate.interface_signature().state_sha256,source_sha=sha(HERE/"certified.py"),
                original_pickup_table=sha(HERE.parent/"event_results/PASSIVE.json"),old_rewards=len(jobs),
                reopened=sum(bool(c["branches"]) for c in cases),branches=sum(len(c["branches"]) for c in cases),
                reopened_by_room=dict(Counter(c["room"] for c in cases if c["branches"])),cases=cases)
    write(HERE/"PICKUP_RECEIPTS.json",result)
    print({k:result[k] for k in ("old_rewards","reopened","branches","reopened_by_room")})


if __name__=="__main__":
    main()
