from concurrent.futures import ProcessPoolExecutor
import gzip,json
from pathlib import Path
from experiments.sa_calibration_round6.reference import read,write
from ..verify import HERE as BONFIRE
from ...shop_orrery.kernel import reader
from ...grids.verify import step
from ... import sentry_receipts as current
HERE=Path(__file__).resolve().parent

def examples():
    for r in read(BONFIRE/'MIXED.json')['records']:
        if any(q.get('prior',{}).get('event')==46 and q['now']['page']=='GRID_UNVERIFIED' for q in r['cases']):
            with gzip.open(BONFIRE.parent/'runs/discovery-mix-1000-v46'/r['shard'],'rt') as f:
                yield next(a for a in map(json.loads,f) if a['seed']==r['seed'])
def to(r,mod=current):
    e=mod.make_engine();s=mod.make_session(e);f=s.reset(r['seed'])
    for action in r['actions'][:-1]:f=step(s,f,action)
    return e,s,f
def inspect(r):
    e,s,f=to(r);rng=reader().random_state(e._source._env);before=f
    f=step(s,f,110);raw=e._raw
    return dict(seed=r['seed'],prefix=r['actions'],start=rng,end=reader().random_state(e._source._env),floor=f.state.vector[3],raw_header=f.state.vector[:32],
                pre=before.state.vector[2968:2983],post=f.state.vector[2968:2983],bindings=[(b.policy_id,b.simulator_id,b.operation) for b in raw.bindings],
                slots=f.state.vector[2683:2706],row={k:(dict(v) if hasattr(v,'items') else v) for k,v in raw.choice_metadata['choices'][0].items()},offers=[d['card_identity']['native_id'] for d in raw.choice_metadata['choices']])
def main():
    with ProcessPoolExecutor(3) as pool:data=list(pool.map(inspect,examples()))
    write(HERE/'INPUTS.json',data)
if __name__=='__main__':main()
