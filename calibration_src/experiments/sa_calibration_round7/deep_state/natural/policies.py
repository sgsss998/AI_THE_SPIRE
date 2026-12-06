"""Zero-prefix A20 Silent route probes. Both policies start at Neow without a recorded action script."""
from argparse import ArgumentParser
from collections import Counter
from importlib import import_module
from pathlib import Path
from time import monotonic
from .run import HERE,follow,replay,write,read
EDITION="experiments.sa_calibration_round7.stores_and_purses"
POLICIES={"survive":(28,34),"poison":(28,35),"safe_route":(36,42),"safe_route_commit":(36,42),"poison_commit":(28,35)}
# Six previously deep development seeds and six early development draws. No acceptance seeds.
SEEDS=(1486411216391137926,4565481097326346611,5014834162515420337,
       5049924155733480102,5257878323317610457,5463921655353796942,
       35,36,59,19,6179986520354738407,7605277700756039606)
def game(seed,policy,edition=EDITION):
    width,flavor=POLICIES[policy]
    r=follow(seed,-width,0,cap=1500,flavor=flavor,edition=import_module(edition),
             explicit_actions=[],opening_record={"receipts":[]},commit_choices=policy.endswith("_commit"))
    r['policy']=policy;r['input_path']="normal reset, empty history and zero stored actions"
    r['independent_replay']=replay(r)
    return r
def suite(edition):
    out=HERE/'development24';out.mkdir(exist_ok=True);results=[];clock=monotonic()
    for seed in SEEDS:
        for policy in ("survive","poison"):
            path=out/(f"{seed}-{policy}.json")
            r=game(seed,policy,edition)
            write(path,r)
            row=dict(seed=seed,policy=policy,peak=r['peak'],inputs=len(r['actions']),end=r['end']['scene'],
                     remaining_hp=r['end']['hp'],reason=r['reason'],runtime_seconds=r['seconds'],
                     repeat=r['independent_replay'],prefix=r['old_prefix'],trace=r['trace'])
            results.append(row)
            print(row,flush=True)
            write(out/'RESULT.json',dict(edition=edition,seed_source="development, includes seeds previously seen to reach the first boss",
                 seeds=list(SEEDS),policies={k:POLICIES[k] for k in ("survive","poison")},completed=len(results),peak=max(x['peak'] for x in results),
                 act2=sum(x['peak']>=18 for x in results),act2_seeds=len({x['seed'] for x in results if x['peak']>=18}),
                 seconds=round(monotonic()-clock,2),outcomes=dict(Counter(x['reason'] for x in results)),runs=results))
if __name__=='__main__':
    p=ArgumentParser();p.add_argument('--seed',type=int);p.add_argument('--policy',choices=tuple(POLICIES),default='survive')
    p.add_argument('--edition',default=EDITION);p.add_argument('--out',type=Path)
    a=p.parse_args()
    if a.seed is None:suite(a.edition)
    else:
        r=game(a.seed,a.policy,a.edition)
        if a.out:write(a.out,r)
        print(r['seed'],r['policy'],r['peak'],r['reason'],len(r['actions']),r['seconds'])
