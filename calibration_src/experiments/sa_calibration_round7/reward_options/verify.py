from concurrent.futures import ProcessPoolExecutor
from collections import Counter
from experiments.sa_calibration_round6.reference import read,write
from ..death_family.verify import step,to
from ..wall.verify import legal
from ..event_results.session import deck,relics
from . import candidate,survey

def cases():
    games={r['seed']:r for r in survey.runs()}
    for g in read(survey.HERE/'V29.json'):
        for p in g['rows']:
            if p['owner'] in ('experiments.sa_calibration_round7.reward_family.certified.Elite','experiments.sa_calibration_round7.reward_family.certified.Treasure'):
                yield g['seed'],games[g['seed']]['actions'][:p['i']],p

def run(job):
    seed,actions,p=job;e,s,f=to(candidate,seed,actions);rights=legal(f)
    assert rights==p['expected']==p['legal'] and f.policy_mask==f.supported_actions and not f.action_gaps
    rows=[]
    for j,a in enumerate(rights):
        if j:e,s,f=to(candidate,seed,actions)
        v=f.state.vector;w=step(s,f,a);o=w.state.vector
        if a==171:assert o[6]==5 and v[:6]==o[:6] and v[12:24]==o[12:24]
        elif a==177:assert w.page=='COMBAT_REWARD' and v[:6]==o[:6]
        elif 105<=a<110:
            belt=list(v[17:22]);belt[a-105]=0;assert list(o[17:22])==belt
        elif 110<=a<170:
            row=v[322+6*(a-110):328+6*(a-110)]
            if row[0]==1:assert deck(o)==deck(v)+((int(row[1]),int(row[2])),)
            if row[0]==15:assert w.page=='CARD_REWARD'
            if row[0]==4:assert o[2]-v[2]==row[1]
            if row[0]==5:assert o[14]==1 and relics(o)==relics(v)
            if row[0]==2:assert relics(o)[:-1]==relics(v) and relics(o)[-1][0]==row[1]
            if row[0]==3:
                new=list(v[17:22]);pos=next((z for z in range(int(v[16])) if not new[z]),None)
                if pos is not None:new[pos]=row[1]
                assert tuple(new)==o[17:22]
        rows.append(dict(action=a,after=w.page,hp=o[:2],gold=o[2],key=o[14],relics=relics(o),belt=o[17:22]))
    return dict(seed=seed,index=len(actions),ranked_outcome=p['outcome'],old_gaps=p['gaps'],page=f.page,offer=p['offers'],verified=rights,branches=rows)
if __name__=='__main__':
    tests=list(cases())
    with ProcessPoolExecutor(3) as pool:results=list(pool.map(run,tests))
    write(survey.HERE/'RESULT.json',results);print(len(results),sum(len(r['branches']) for r in results),flush=True)
