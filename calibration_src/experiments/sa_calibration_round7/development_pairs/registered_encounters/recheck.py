"""Replay the registered stops in the first 48 complete historical shards on the combined version."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import gzip,json
from ... import campaign
from ..registered_permanent_grids.capture import BATCH
from ..combined_hand_and_sear.campaign import run_job
from . import edition

HERE=Path(__file__).resolve().parent
def manifest():
    source=campaign.read(BATCH/'manifest.json')
    jobs=source['jobs']
    paths=[BATCH/f'shard-{i:04d}.jsonl.gz' for i in range(48)]
    cases=[]
    for i,file in enumerate(paths):
        with gzip.open(file,'rt') as stream:rows=[json.loads(line) for line in stream]
        assert len(rows)==100
        for j,row in enumerate(rows,i*100):
            assert jobs[j]['seed']==row['seed']
            if row['reason'] in ('loss','win') and not row['incomplete_action_sets']:continue
            cases.append(dict(job=jobs[j],old_reason=row['reason'],old_page=row['page'],old_floor=row['engine_floor'],
                              old_actions=row['actions'],old_trace=row['trace_sha256']))
    result=dict(signature=edition.interface_signature().state_sha256,historical_games=4800,original=capture_digest(),
                shards={p.name:campaign.sha(p) for p in paths},cases=cases)
    file=HERE/'COHORT.json'
    if file.is_file():
        if campaign.read(file)!=result:raise ValueError('The registered source or combined runtime changed')
    else:campaign.write(file,result)
    return cases

def capture_digest():return campaign.sha(BATCH/'manifest.json')

def replay(args):
    case,folder=args;job=case['job'];file=folder/f"{job['index']:04d}.json"
    if file.exists():
        saved=campaign.read(file)
        assert saved['old_trace']==case['old_trace'] and saved['index']==job['index']
        return saved
    _,raw=run_job(job,edition.__name__,2000)
    data=json.loads(raw)
    assert data['determinism']['matched']
    n=len(case['old_actions'])
    first=next((i for i,(a,b) in enumerate(zip(case['old_actions'],data['actions'])) if a!=b),None)
    info=dict(index=job['index'],seed=job['seed'],old_trace=case['old_trace'],old_steps=n,first_input_change=first,
              old_reason=case['old_reason'],old_page=case['old_page'],reason=data['reason'],page=data['page'],
              steps=len(data['actions']),trace=data['trace_sha256'],floor=data['engine_floor'],cause=data['cause'],partial=data['incomplete_action_sets'])
    campaign.write(file,info)
    return info

def run():
    from collections import Counter
    cases=manifest();folder=HERE/edition.interface_signature().state_sha256
    folder.mkdir(exist_ok=True)
    print('registered',len(cases),folder.name,flush=True)
    with ProcessPoolExecutor(2) as workers:results=list(workers.map(replay,((c,folder) for c in cases)))
    outcomes=dict(Counter(r['reason'] for r in results))
    campaign.write(HERE/'RECHECK.json',dict(registered=campaign.sha(HERE/'COHORT.json'),outcomes=outcomes,cases=results))
    print(outcomes,flush=True)

if __name__=='__main__':run()
