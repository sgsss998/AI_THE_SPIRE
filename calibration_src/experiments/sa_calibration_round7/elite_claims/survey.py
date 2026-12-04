import gzip,json
from pathlib import Path
from .. import belt_and_hand as old
from ..death_family.verify import to
from ..shop_range.audit import REL,POT
from ..event_results.session import TYPES,relics,deck
from ..wall.verify import legal
from experiments.sa_calibration_round6.reference import write
HERE=Path(__file__).resolve().parent

def records():
    source=HERE.parent/'runs'
    survey=json.loads((HERE.parent/'reward_family/V21_SURVEY.json').read_text())
    original={r['seed'] for r in survey if r['post'][5]==4}
    seen={}
    for n in ('discovery-300-v21','discovery-300-v25'):
        for p in sorted((source/n).glob('shard-*.gz')):
            for r in map(json.loads,gzip.open(p,'rt')):
                if (n.endswith('21') and r['seed'] in original) or (n.endswith('25') and r['page']=='REWARD_UNVERIFIED'):
                    seen[r['seed']]=(n,r)
    return list(seen.values())
def run(job):
    group,r=job
    e,s,f=to(old,r['seed'],r['actions']);v=f.state.vector
    if v[6:9]!=(2,0,4) or f.page!='REWARD_UNVERIFIED':return None
    rows=[(x['kind'],*x['parameters'][:2],x['legal']) for x in e._source._current.choice_metadata['choices']]
    env=e._source._env
    out=dict(group=group,seed=r['seed'],actions=len(r['actions']),floor=v[3],held=[REL[i] for i,n in relics(v)],belt=v[17:22],rows=rows)
    for j,(k,c,u,ok) in enumerate(rows):
        if k==2:
            out['drop']=REL[int(c)];trial=env.clone();trial.step(81+j);w=trial.observe()
            out['current_cards']=[(int(z[1]),TYPES[str(int(z[1])-1)],int(z[2])) for z in rows if z[0]==1]
            out['new_cards']=[(int(w[i+1]),TYPES[str(int(w[i+1])-1)],int(w[i+2])) for i in range(322,706,6) if w[i]==1]
            out['relics_after']=relics(w)
    return out
if __name__=='__main__':
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(3) as pool:rows=[x for x in pool.map(run,records()) if x]
    write(HERE/'SURVEY.json',rows)
    for r in rows:print(r['seed'],r['held'],r.get('drop'),r['current_cards'],r['new_cards'],r['belt'],flush=True)
