"""Run the original strategy twice per registered finding and retain the new first disagreement."""
import json
from concurrent.futures import ProcessPoolExecutor
from .inspect_cases import HERE
from ... import campaign
from ..combined_hand_and_sear.campaign import run_job
from . import edition

def one(case):
    job=case['job'];i=job['index']
    _,blob=run_job(job,edition.__name__,2000)
    r=json.loads(blob)
    assert r['determinism']['matched'] and r['determinism']['repeat_trace_sha256']==r['trace_sha256']
    first=next((j for j,(a,b) in enumerate(zip(r['actions'],case['prefix'])) if a!=b),None)
    return dict(index=i,seed=job['seed'],old_boundary=len(case['prefix']),unchanged_prefix=first is None and len(r['actions'])>=len(case['prefix']),
        reason=r['reason'],floor=r['summary_floor'],decisions=len(r['actions']),trace=r['trace_sha256'],cause=r['cause'],partial=r['incomplete_action_sets'])
def run():
    source=campaign.read(HERE/'CURRENT.json')
    with ProcessPoolExecutor(2) as pool:
        results=list(pool.map(one,source['cases']))
    campaign.write(HERE/'NATURAL.json',dict(signature=edition.interface_signature().state_sha256,cases=results))
    for r in results:print(r['index'],r['old_boundary'],r['decisions'],r['reason'],r['floor'],r['cause'],flush=True)
if __name__=='__main__':run()
