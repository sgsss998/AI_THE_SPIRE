import gzip,json
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from .. import city_claims
from ..event_results.session import relics,deck,TYPES
from ..shop_range.audit import REL,POT
from ..death_family.verify import to,step
from ..wall.verify import legal
from experiments.sa_calibration_round6.reference import write
HERE=Path(__file__).resolve().parent
def records():
    folder=HERE.parent/'runs/discovery-300-v30'
    return [r for p in sorted(folder.glob('shard-*.gz')) for r in map(json.loads,gzip.open(p,'rt')) if r['page'] in ('REWARD_UNVERIFIED','GRID_UNVERIFIED')]
def run(r):
    e,s,f=to(city_claims,r['seed'],r['actions'][:-1]);v=f.state.vector;f=step(s,f,r['actions'][-1]);w=f.state.vector
    rows=e._source._current.choice_metadata['choices']
    return dict(seed=r['seed'],prefix=len(r['actions']),before=v[:31],after=w[:31],offers=[(d['kind_name'],*d['parameters'],d['legal']) for d in rows],
        holders=[(REL[i],n) for i,n in relics(v)],outgoing=[(REL[i],n) for i,n in relics(w)],old_deck=deck(v),new_deck=deck(w),gaps=f.action_gaps)
if __name__=='__main__':
    with ProcessPoolExecutor(3) as pool:cases=list(pool.map(run,records()))
    write(HERE/'V30.json',cases)
    for r in cases:print(r['seed'],r['holders'],r['after'][:10],r['offers'],flush=True)
