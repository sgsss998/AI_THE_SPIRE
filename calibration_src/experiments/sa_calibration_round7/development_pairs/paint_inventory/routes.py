"""Recheck the original development jobs through the next outcome after verifying the exact upgrades."""
from concurrent.futures import ProcessPoolExecutor
import json
from .compare import HERE,COHORT
from . import edition
from ... import campaign
from ..rescore import score
from ...deep_state.historical_routes.current.build_paths.panache.wide import campaign as runner

def one(i):
    source=campaign.read(COHORT/'cases'/f'{i}.json')
    _,raw=runner.worker(source['job'],edition.__name__,2000)
    row=score(json.loads(raw))
    assert row['repeat']
    return dict(index=i,job=source['job'],result=row)
def run():
    ids=[r['index'] for r in campaign.read(HERE/'PUBLIC.json')['results']]
    with ProcessPoolExecutor(2) as pool:rows=list(pool.map(one,ids))
    campaign.write(HERE/'ROUTES.json',dict(signature=edition.interface_signature().state_sha256,results=rows))
    print([(r['index'],r['result']['reason'],r['result']['flagged']) for r in rows],flush=True)
if __name__=='__main__':run()
