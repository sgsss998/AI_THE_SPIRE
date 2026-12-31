from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from ..elite_claims import survey,fixed_cases
from ..death_family.verify import to,step
from ..wall.verify import legal
from ..treasure_claims.verify import options
from ..event_results.session import relics,deck
from experiments.sa_calibration_round6.reference import write
from . import candidate
HERE=Path(__file__).resolve().parent
def jobs():
    return fixed_cases.records()+[x for x in survey.records() if x[1]['seed'] in (4040746387462698126,7190095831125284028)]
def run(job):
    group,r=job
    def fresh():return to(candidate,r['seed'],r['actions'])
    e,s,f=fresh();v=f.state.vector;opts=options(f);print(r['seed'],f.page,legal(f),getattr(e._inner.delegate,'_carry_chest',None),flush=True)
    assert f.page=='COMBAT_REWARD' and not f.action_gaps
    routes=[[171],[4,171]]
    if 2 in opts:routes +=[[2,4,171],[5,4,171]]
    else:
        new=step(s,f,opts[15]);routes.extend([[15,177,4,15,('card',a),171] for a in legal(new) if 110<=a<170])
    output=[]
    for path in routes:
        e,s,f=fresh();branch=[]
        for k in path:
            before=f.state.vector;a=k[1] if isinstance(k,tuple) else k if k in (171,177) else options(f)[k]
            row=before[322+6*(a-110):328+6*(a-110)] if 110<=a<170 else None
            f=step(s,f,a);w=f.state.vector
            if k==4:assert w[2]==before[2]+row[1]
            if isinstance(k,tuple):assert deck(w)==deck(before)+((int(row[1]),int(row[2])),)
            if k==5:assert w[14]==1 and relics(w)==relics(before)
            if k==171:assert w[6]==5
            else:assert not f.action_gaps and f.policy_mask==f.supported_actions
            branch.append(dict(action=a,kind=k,row=row,page=f.page,gold=w[2],relics=relics(w),deck=deck(w)))
        output.append(branch)
    return dict(seed=r['seed'],prefix=len(r['actions']),folder=group,initial_deck=deck(v),initial_gold=v[2],routes=output)
if __name__=='__main__':
    with ProcessPoolExecutor(2) as pool:r=list(pool.map(run,jobs()))
    write(HERE/'RESULT.json',r)
