import gzip,json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from experiments.sa_calibration_round6.reference import read,write
from experiments.wing_removal_640.session import current_deck
from ... import sentry_receipts as prior
from ...grids.verify import step
from ...grids.session import KNOWN_CARDS
from ..verify import HERE as BONFIRE
HERE=Path(__file__).resolve().parent
def jobs():
    for rec in read(BONFIRE/'MIXED.json')['records']:
        if any(q['now']['page']=='GRID_UNVERIFIED' and q['now']['data'][0]==3 and q['prior']['room']==2 for q in rec['cases']):
            with gzip.open(BONFIRE.parent/'runs/discovery-mix-1000-v46'/rec['shard'],'rt') as f:
                yield next(r for r in map(json.loads,f) if r['seed']==rec['seed'])
def to(r,mod=prior):
    e=mod.make_engine();s=mod.make_session(e);f=s.reset(r['seed'])
    for a in r['actions'][:-1]:f=step(s,f,a)
    return e,s,f
def inspect(r):
    e,s,before=to(r);f=step(s,before,r['actions'][-1])
    ids=e._source._backend.CARD_IDS;deck=current_deck(e)
    return dict(seed=r['seed'],prior=before.state.vector[:32],pre_binds=list(keys_tuple(b) for b in e._raw.bindings),
                source=r['actions'],after=f.state.vector[:32],bottles=f.state.vector[3114:3118],
                permanent=[[ids[row[0]-1],*row] for row in deck],missing_names=[ids[row[0]-1] for row in deck if ids[row[0]-1] not in KNOWN_CARDS])
def keys_tuple(b):return [b.policy_id,b.simulator_id,b.operation]
if __name__=='__main__':
    with ProcessPoolExecutor(2) as w:out=list(w.map(inspect,jobs()))
    write(HERE/'INPUTS.json',out)
