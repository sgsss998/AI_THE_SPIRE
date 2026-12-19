"""Follow the pre-registered policy beyond event loot from ordinary opening seeds."""
from pathlib import Path
import gzip
import json
from ...combined_combat_belts import campaign
from .. import baseline
from . import edition
HERE=Path(__file__).resolve().parent

def run():
    results=[]
    for case in baseline.cases():
        idx=case['index'];old=json.load(gzip.open(HERE.parent/f'route-{idx}.json.gz'))
        if old['page']!='REWARD_UNVERIFIED':continue
        _,payload=campaign.worker(case['job'],edition.__name__,2000)
        row=json.loads(payload);prefix=old['actions']
        assert row['actions'][:len(prefix)]==prefix and row['determinism']['matched']
        assert len(row['actions'])>len(prefix) and row['engine_floor']>=old['engine_floor']
        name=f'route-{idx}.json.gz';(HERE/name).write_bytes(gzip.compress(payload.encode(),mtime=0))
        item=dict(index=idx,seed=case['seed'],old_floor=old['engine_floor'],old_steps=len(prefix),floor=row['engine_floor'],
                  steps=len(row['actions']),outcome=row['reason'],stopped=row['page'],cause=row['cause'],trace=row['trace_sha256'],source=name)
        results.append(item);print(item,flush=True)
    (HERE/'ROUTES.json').write_text(json.dumps(results,indent=2)+'\n')
if __name__=='__main__':run()
