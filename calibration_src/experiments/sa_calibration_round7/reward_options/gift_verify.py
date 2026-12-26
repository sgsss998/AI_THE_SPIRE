from concurrent.futures import ProcessPoolExecutor
from . import survey,gift_candidate
from ..death_family.verify import to,step
from ..wall.verify import legal
from ..event_results.session import deck,relics
from experiments.sa_calibration_round6.reference import read,write
def cases():
    runs={r['seed']:r for r in survey.runs()}
    for g in read(survey.HERE/'V29.json'):
        for p in g['rows']:
            if p['owner'].endswith(('TinyHouseReward','BellReward')):yield g['seed'],runs[g['seed']]['actions'][:p['i']],p
def run(job):
    seed,prefix,p=job;out=[]
    def fresh():return to(gift_candidate,seed,prefix)
    e,s,f=fresh();rights=legal(f)
    assert rights==p['expected'] and not f.action_gaps and f.policy_mask==f.supported_actions,(seed,f.page,f.action_gaps,rights,p['expected'])
    for a in rights:
        e,s,f=fresh();v=f.state.vector;w=step(s,f,a);now=w.state.vector
        if a==171:assert now[6]==5
        elif a==177:assert w.page=='COMBAT_REWARD'
        elif a in (105,106):
            bb=list(v[17:22]);bb[a-105]=0;assert now[17:22]==tuple(bb) and now[:3]==v[:3]
        elif 110<=a<170:
            slot=322+6*(a-110);k=v[slot]
            if k==2: assert relics(now)[-1][0]==v[slot+1]
            if k==1: assert deck(now)==deck(v)+((v[slot+1],v[slot+2]),)
            if k==4: assert now[2]==v[2]+v[slot+1]
        out.append(dict(action=a,hp=now[:2],gold=now[2],belt=now[17:22],relics=relics(now)))
    return dict(seed=seed,prefix=len(prefix),old=p['legal'],verified=rights,branches=out)
if __name__=='__main__':
    with ProcessPoolExecutor(2) as pool:out=list(pool.map(run,cases()))
    write(survey.HERE/'GIFTS.json',out);print(len(out),sum(len(r['branches']) for r in out))
