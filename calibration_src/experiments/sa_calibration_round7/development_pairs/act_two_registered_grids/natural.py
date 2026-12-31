"""Continue each registered strategy twice and retain every ordinary public input."""
import gzip,json,sys
from . import source,edition
from ..joint_discovery_replay import campaign as registered

def run(index):
    old=source.case(index);job=old['job'];idx,raw=registered.run_job(job,edition.__name__,2000)
    row=json.loads(raw);prefix=old['actions']
    assert idx==index and prefix==row['actions'][:len(prefix)] and len(row['actions'])>len(prefix)
    assert row['determinism']['matched'] and row['determinism']['repeat_trace_sha256']==row['trace_sha256']
    route=source.HERE/f'route-{index}.json.gz';route.write_bytes(gzip.compress(raw.encode(),mtime=0))
    out=dict(index=index,seed=job['seed'],strategy=row['strategy'],version=edition.interface_signature().state_sha256,prior_inputs=len(prefix),
        total_inputs=len(row['actions']),floor=row['engine_floor'],reason=row['reason'],page=row['page'],cause=row['cause'],first_partial=row['first_partial'],
        warnings=row['incomplete_action_sets'],trace=row['trace_sha256'],route=source.campaign.sha(route),repeat=row['determinism'])
    source.campaign.write(source.HERE/f'NATURAL_{index}.json',out)
    print(index,row['reason'],row['engine_floor'],len(row['actions']),row['incomplete_action_sets'],row['cause'],flush=True)
if __name__=='__main__':
    for i in map(int,sys.argv[1:]) if sys.argv[1:] else (1052,2353):run(i)
