"""Rerun all 170 previously registered exceptions, keeping full deterministic routes."""
import gzip
import json
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from ... import campaign
from ..combined_hand_and_sear.campaign import run_job
from ..registered_encounters import recheck as parent
from . import edition

HERE = Path(__file__).resolve().parent
REGISTRY = parent.HERE / 'COHORT.json'
REGISTRY_DIGEST = '2e2fbcb9f1a703563e07ba91401d2db7305bb4e969e155a34392f58b3e83d7e8'

def registration():
    assert campaign.sha(REGISTRY) == REGISTRY_DIGEST
    cases = campaign.read(REGISTRY)['cases']
    assert len({c['job']['index'] for c in cases}) == len(cases) == 170
    return cases

def run_case(case):
    job = case['job']
    signature = edition.interface_signature().state_sha256
    folder = HERE / 'routes' / signature
    folder.mkdir(parents=True, exist_ok=True)
    trace = folder / ('%04d.json.gz' % job['index'])
    info = trace.with_suffix('.receipt.json')
    if info.is_file() and trace.is_file():
        old = campaign.read(info)
        if (old['signature'],old['seed'],old['registry'],old['trace']) == (signature,job['seed'],REGISTRY_DIGEST,campaign.sha(trace)):
            return old
    index, encoded = run_job(job, edition.__name__, 2000)
    data = json.loads(encoded)
    assert index == job['index'] and data['seed'] == job['seed'] and data['determinism']['matched']
    inputs = data['actions']
    first = next((j for j,(a,b) in enumerate(zip(case['old_actions'],inputs)) if a != b),None)
    tmp = trace.with_suffix('.partial')
    tmp.write_bytes(gzip.compress(encoded.encode(),mtime=0))
    tmp.replace(trace)
    row = dict(index=index, seed=job['seed'], registry=REGISTRY_DIGEST, signature=signature, trace=campaign.sha(trace),
        old_reason=case['old_reason'], reason=data['reason'], page=data['page'], floor=data['engine_floor'],
        decisions=len(inputs), cause=data['cause'], incomplete=data['incomplete_action_sets'], first_partial=data['first_partial'],
        first_changed_input=first)
    pending = info.with_suffix('.partial')
    campaign.write(pending,row)
    pending.replace(info)
    return row

def run():
    cases = registration()
    with ProcessPoolExecutor(2) as pool:
        rows = list(pool.map(run_case,cases))
    previous = {r['index']:r for r in campaign.read(parent.HERE/'RECHECK.json')['cases']}
    def status(reason, gaps):
        return 'clean_natural' if reason in ('loss','win') and not gaps else 'natural_with_gaps' if reason in ('loss','win') else reason
    counts = Counter()
    movements = Counter()
    for r in rows:
        prior = previous[r['index']]
        before, after = status(prior['reason'],prior['partial']),status(r['reason'],r['incomplete'])
        counts[after] += 1
        movements[(before,after)] += 1
    result = dict(registry=REGISTRY_DIGEST, signature=edition.interface_signature().state_sha256,
        checked=len(rows), counts=counts, changes=[dict(previous=a, current=b, count=v) for (a,b),v in sorted(movements.items())], cases=rows)
    campaign.write(HERE/'RECHECK.json',result)
    print(result['counts'],flush=True)

if __name__ == '__main__':
    run()
