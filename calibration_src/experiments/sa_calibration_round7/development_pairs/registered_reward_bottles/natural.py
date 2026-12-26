"""Repeat each affected registered episode and retain its first remaining defect."""
import gzip
import json
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from ..calibrated_worker import build
from ..registered_dagger_roster.integration import geometry_for
from ..registered_joint_boundaries import campaign,edition as base,policy_geometry as base_geometry
from ..registered_discovery_repairs.exceptions import classify
from ..registered_unified_candidate.batch import write_atomic
from .source import HERE
from . import candidate

candidate.runtime.parent_edition=base
layout=geometry_for(candidate.runtime,base_geometry)
worker=build(layout)

def trial(case):
    rec=campaign.files.read(HERE/'cases'/f"{case['index']:04}.json")
    i,row=worker(rec['job'],candidate.__name__,2000)
    parsed=json.loads(row)
    if (i!=case['index'] or not parsed['determinism']['matched'] or
        parsed['trace_sha256']!=parsed['determinism']['repeat_trace_sha256'] or
        campaign.receipt(parsed,rec['job'])!=parsed['audited_process_sha256']):
        raise ValueError(f'Invalid repeat: {i}')
    path=HERE/'natural'/f'{i:04}.json.gz'
    write_atomic(path,gzip.compress(row.encode(),mtime=0))
    first=min([e['step'] for e in (parsed['first_semantic'],parsed['first_partial']) if e]
              +([] if parsed['reason'] in ('loss','win') else [len(parsed['actions'])]),default=None)
    old=next((HERE.parent/'registered_unified_candidate/cohort'/rec['sig']).glob(f'*/routes/{i:04}.json.gz'))
    with gzip.open(old,'rt') as stream: prior=json.load(stream)['row']
    prefix=rec['step']
    return dict(index=i,source=rec['route'],archive=campaign.files.sha(path),end=parsed['reason'],
                floor=parsed['engine_floor'],decisions=len(parsed['actions']),old_step=prefix,
                matches_prefix=parsed['actions'][:prefix]==prior['actions'][:prefix],
                first=first,flags=classify(parsed),cause=parsed['cause'])

def run():
    population=campaign.files.read(HERE/'CASES.json')
    with ProcessPoolExecutor(3) as pool: summary=list(pool.map(trial,population['rows']))
    results=dict(signature=candidate.interface_signature().state_sha256,includes=len(summary),
                 end=dict(Counter(r['end'] for r in summary)),rows=summary)
    campaign.files.write(HERE/'NATURAL.json',results)
    print(results['end'],len(summary),flush=True)

if __name__=='__main__':run()
