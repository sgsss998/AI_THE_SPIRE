from pathlib import Path
import gzip,json
from experiments.sa_calibration_round6.reference import write,sha
from ..combat_rewards import v10_claims as base
from ..event_results import session as events
from ..wall.verify import step,legal
from . import candidate

HERE=Path(__file__).resolve().parent
FIXED=base.survey.HERE.parent/'regression'/base.SIG/'games.jsonl.gz'

def reach(seed):
    row=next(x for x in map(json.loads,gzip.open(FIXED,'rt')) if x['seed']==seed)
    s=candidate.make_session();f=s.reset(seed)
    for a in row['actions']:f=step(s,f,a)
    return s,f


def scenario(seed,order,prefer_bowl):
    s,f=reach(seed)
    assert f.page=='COMBAT_REWARD',(seed,f.page)
    log=[]
    def choose(a):
        nonlocal f
        v=f.state.vector;start=322+6*(a-110)
        r=list(v[start:start+6]) if 110<=a<170 else None
        initial=dict(hp=v[0],max_hp=v[1],gold=v[2],deck=list(events.deck(v)),potions=list(v[17:17+int(v[16])]))
        before=f.page;f=step(s,f,a);w=f.state.vector
        after=dict(hp=w[0],max_hp=w[1],gold=w[2],deck=list(events.deck(w)),potions=list(w[17:17+int(w[16])]))
        log.append(dict(before=before,action=a,row=r,after=f.page,assets_before=initial,assets_after=after))
        return r
    def offered(k):
        return [a for a in legal(f) if 110<=a<170 and f.state.vector[322+6*(a-110)]==k]
    bundles=len(offered(15))
    for n in range(bundles):
        group=order if n==0 else 0
        choose(offered(15)[group]);face=list(f.state.vector[322:340])
        choose(177);choose(offered(15)[group])
        assert list(f.state.vector[322:340])==face
        candidates=offered(14) if prefer_bowl else []
        if not candidates:
            candidates=offered(1)
            if seed==3000026:
                candidates=[a for a in candidates if f.state.vector[324+6*(a-110)]==1 and
                            events.TYPES[str(int(f.state.vector[323+6*(a-110)])-1)]=='SKILL']
        choose(candidates[-1])
    for a in (4,3):
        choices=offered(a)
        if choices:
            if a==3 and all(f.state.vector[17:17+int(f.state.vector[16])]):
                choose(choices[0]);choose(next(i for i in legal(f) if 105<=i<110))
            choose(offered(a)[0])
    assert not [a for a in legal(f) if 110<=a<170]
    choose(171);assert f.state.vector[6]==5
    return dict(seed=seed,first_bundle=order,prefer_max_hp=prefer_bowl,log=log)


def main():
    cases=[]
    for seed in (2000023,5000056):
        for order in (0,1):cases.append(scenario(seed,order,False))
    for seed in (9000035,17000016):
        for bowl in (False,True):cases.append(scenario(seed,0,bowl))
    cases.append(scenario(3000026,0,False))
    cases.extend(scenario(seed,0,False) for seed in (4000035,9000060))
    write(HERE/'RESULT.json',dict(signature=candidate.interface_signature().state_sha256,source_fixed=sha(FIXED),cases=cases))
    print([(r['seed'],r['first_bundle'],r['prefer_max_hp'],len(r['log'])) for r in cases])
if __name__=='__main__':main()
