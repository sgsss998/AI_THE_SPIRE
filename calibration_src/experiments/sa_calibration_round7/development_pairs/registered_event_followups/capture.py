"""Find the actual first menu on both published editions for new Fish and Library stops."""
from pathlib import Path
from ... import campaign
from ..registered_permanent_grids import capture
from ..unified_physical_calibration import edition

HERE=Path(__file__).resolve().parent

def job_record(index):
    from gzip import open as gzopen
    import json
    shard=capture.BATCH/f'shard-{index//100:04d}.jsonl.gz'
    job=campaign.read(capture.BATCH/'manifest.json')['jobs'][index]
    with gzopen(shard,'rt') as src:
        old=next(json.loads(line) for j,line in enumerate(src) if j==index%100)
    assert job['index']==index and old['seed']==job['seed'] and old['reason']=='unsupported'
    return job,old,campaign.sha(shard)

def run(index):
    job,record,shard=job_record(index)
    route=record['actions']
    outcomes=[]
    for module in (capture.edition,edition):
        e,s,f=capture.replay(module,job,route[:-1])
        before=capture.snapshot(e,f)
        f=capture.step(s,f,route[-1])
        after=capture.snapshot(e,f)
        outcomes.append(dict(version=module.interface_signature().state_sha256,before=before,after=after))
    assert outcomes[0]['after']['page']==record['page']
    path=HERE/f'CASE_{index}.json'
    campaign.write(path,dict(job=job,actions=route,source_shard_sha256=shard,source_trace=record['trace_sha256'],menus=outcomes))
    for side in outcomes:
        pre,post=side['before'],side['after']
        print(index,pre['page'],post['page'],len(post['public']),pre['belt'],pre['relics'],post['relics'],post['deck'][len(pre['deck']):],flush=True)

if __name__=='__main__':
    import sys
    for raw in sys.argv[1:]:run(int(raw))
