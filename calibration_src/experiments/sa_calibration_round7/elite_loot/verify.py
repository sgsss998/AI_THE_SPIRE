from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from experiments.sa_calibration_round6.reference import sha,write
from ..special_loot import fixed,verify as base
from ..wall.verify import legal,step
from ..event_results import session as events
from . import candidate

HERE=Path(__file__).resolve().parent
SEEDS=[1000054,2000016,2000061,8000010,17000023]

def scenario(seed,relic_first):
    reach=_local_dependencies(base.reach,candidate=candidate,FIXED=fixed.V14)
    s,f=reach(seed);assert f.page=='COMBAT_REWARD'
    hist=[]
    def claim(a):
        nonlocal f
        old=f.state.vector;row=list(old[322+6*(a-110):328+6*(a-110)]) if 110<=a<170 else None
        oldlegal=legal(f)
        f=step(s,f,a);new=f.state.vector
        hist.append(dict(action=a,shown=row,legal=oldlegal,before_hp_gold=list(old[:3]),after_hp_gold=list(new[:3]),
                         before_belt=list(old[17:19]),after_belt=list(new[17:19]),before_relics=events.relics(old),after_relics=events.relics(new),
                         before_deck=events.deck(old),after_deck=events.deck(new)))
    def find(kind):
        return next((a for a in legal(f) if 110<=a<170 and f.state.vector[322+6*(a-110)]==kind),None)
    for kind in ([2,15,4,3] if relic_first else [4,3,15,2]):
        a=find(kind)
        if a is None:
            assert kind==3
            continue
        claim(a)
        if kind==15:
            claim(177);claim(find(15));claim(find(1))
    assert find(2) is None and find(15) is None and find(4) is None and find(3) is None
    claim(171);assert f.state.vector[6]==5
    return dict(seed=seed,relic_first=relic_first,history=hist)

def job(seed):return [scenario(seed,o) for o in (True,False)]
if __name__=='__main__':
    with ProcessPoolExecutor(max_workers=2) as pool:cases=sum(pool.map(job,SEEDS),[])
    write(HERE/'RESULT.json',dict(signature=candidate.interface_signature().state_sha256,source=sha(fixed.V14),cases=cases))
    print(len(cases))
