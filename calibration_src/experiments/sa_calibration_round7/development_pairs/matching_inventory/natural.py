"""Replay each original policy, game seed and independent process from floor zero after the menu repair."""
from concurrent.futures import ProcessPoolExecutor
from collections import Counter
from . import positions,edition
from ... import campaign
from ..v77 import campaign as runner
import json

def one(case):
    c=campaign.read(positions.HERE/f'CASE_{case}.json')
    _,data=runner.worker(c['job'],edition.__name__,2000);row=json.loads(data)
    n=len(c['prefix']);assert row['actions'][:n]==c['prefix'] and len(row['actions'])>n and row['determinism']['matched'],(case,row['reason'],n,len(row['actions']))
    reports=row.get('first_partial_scene') or row.get('first_partial') or row.get('first_partial_evidence')
    info=dict(index=case,seed=c['seed'],start_floor=c['floor'],prefix_verified=n,actions=len(row['actions']),floor=row['engine_floor'],reason=row['reason'],
              gaps=row.get('cause'),trace=row['trace_sha256'],repeat=row['determinism'],incomplete=row.get('incomplete_action_sets'),first_partial=reports,
              first_semantic_issue=row.get('first_semantic_issue'),process=row['process_rng'],scenes=row['scene_counts'])
    campaign.write(positions.HERE/f'NATURAL_{case}.json',info);print(case,n,info['floor'],info['reason'],flush=True)
    return info

if __name__=='__main__':
    ids=campaign.read(positions.HERE/'POSITIONS.json')['indices']
    with ProcessPoolExecutor(1) as pool:rows=list(pool.map(one,ids))
    campaign.write(positions.HERE/'NATURAL.json',dict(count=len(rows),outcomes=dict(Counter(x['reason'] for x in rows)),cases=[x['index'] for x in rows]))
