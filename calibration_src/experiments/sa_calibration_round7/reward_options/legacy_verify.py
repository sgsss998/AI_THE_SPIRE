from concurrent.futures import ProcessPoolExecutor
from . import chest_candidate as runtime,survey,legacy_chests as old
from ..wall.verify import legal
from ..death_family.verify import to,step
from ..treasure_claims.verify import options
from experiments.sa_calibration_round6.reference import read,write

def cases():
    sources={r['seed']:r for r in survey.runs()}
    for g in read(survey.HERE/'V29.json'):
        for p in g['rows']:
            if p['owner'].endswith(('ChestRewards','InkBottleChest')):yield g['seed'],sources[g['seed']]['actions'][:p['i']],p
def run(job):
    seed,actions,p=job
    def fresh():return to(runtime,seed,actions)
    e,s,f=fresh();rights=legal(f);assert rights==p['expected'] and not f.action_gaps and f.policy_mask==f.supported_actions,(seed,rights,p['expected'],f.action_gaps)
    branches=[]
    for a in rights:
        e,s,f=fresh();v=f.state.vector;w=step(s,f,a).state.vector
        if 110<=a<170:
            cell=v[322+6*(a-110):328+6*(a-110)]
            if cell[0]==2:
                assert old.core.relics(w)==old.core.relics(v)+((cell[1],old.COUNTERS[cell[1]]),)
                assert not w[14] and not any(w[i] in (2,5) for i in range(322,706,6))
            if cell[0]==5:assert w[14] and old.core.relics(w)==old.core.relics(v)
            if cell[0]==4:assert w[2]==v[2]+cell[1]
        elif a==171:assert w[6]==5
        elif 105<=a<110:
            belt=list(v[17:22]);belt[a-105]=0;assert tuple(belt)==w[17:22]
        branches.append(dict(action=a,hp=w[:2],gold=w[2],relics=old.core.relics(w),key=w[14],belt=w[16:22],
             upgrades=[i for i,(x,y) in enumerate(zip(old.core.deck(v),old.core.deck(w))) if x!=y]))
    return dict(seed=seed,prefix=len(actions),outcome=p['outcome'],old=p['legal'],new=rights,branches=branches)
if __name__=='__main__':
    with ProcessPoolExecutor(3) as pool:data=list(pool.map(run,cases()))
    write(survey.HERE/'LEGACY_CHESTS.json',data);print(len(data),sum(len(r['branches']) for r in data),flush=True)
