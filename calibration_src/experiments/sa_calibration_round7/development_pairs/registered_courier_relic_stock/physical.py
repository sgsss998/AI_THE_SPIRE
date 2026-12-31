"""Replay the eight registered inventories and compare every underlying relic sale independently."""
from concurrent.futures import ProcessPoolExecutor
import json,gzip
from . import original
from ..registered_shop_frontiers import source,positions
from ..registered_shop_acquisitions import inspect

def scalar(o):
    return o.item()
def one(i):
    c=source.files.read(source.HERE/f'CASE_{i}.json')
    e,s,f=source.replay(source.edition,c['job'],c['prefix'])
    env=e._source._env;backend=e._source._backend
    before=inspect.read(env,backend);pools=positions.snapshot(env)
    outcomes=[]
    for row in c['missing_physical_offers']:
        if row['kind']!=2:continue
        slot=row['slot'];trial=env.clone();assert trial.is_valid(81+slot) and trial.step(81+slot)
        after=inspect.read(trial,backend)
        outcomes.append(dict(slot=slot,bought=row['name'],after=after,pools_after=positions.snapshot(trial)))
    data=dict(index=i,path=source.files.sha(source.HERE/f'CASE_{i}.json'),before=before,pools_before=pools,sales=outcomes)
    source.files.write(original.HERE/f'PHYSICAL_{i}.json',json.loads(json.dumps(data,default=scalar)))
    print(i,len(outcomes),flush=True)
if __name__=='__main__':
    with ProcessPoolExecutor(2) as pool:list(pool.map(one,sorted({i for i,j in original.cases()})))
