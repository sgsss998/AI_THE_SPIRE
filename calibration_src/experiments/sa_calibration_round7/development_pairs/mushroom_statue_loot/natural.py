import gzip
import json
from . import source,edition
from ..joint_discovery_replay import campaign as runner

def run():
    case=source.campaign.read(source.CASE)
    job=case['job'];_,payload=runner.run_job(job,edition.__name__,2000);row=json.loads(payload)
    assert row['actions'][:len(case['actions'])]==case['actions'] and len(row['actions'])>len(case['actions'])
    assert row['determinism']['matched'] and row['trace_sha256']==row['determinism']['repeat_trace_sha256']
    archive=source.HERE/'route-804.json.gz'
    archive.write_bytes(gzip.compress(payload.encode(),mtime=0))
    result=dict(index=804,seed=job['seed'],policy=job['strategy'],steps=len(row['actions']),floor=row['engine_floor'],
                outcome=row['reason'],cause=row['cause'],warnings=row['incomplete_action_sets'],previous_steps=len(case['actions']),
                trace=row['trace_sha256'],archive=archive.name,archive_sha256=source.campaign.sha(archive),signature=edition.interface_signature().state_sha256)
    source.campaign.write(source.HERE/'NATURAL.json',result)
    print(result,flush=True)
if __name__=='__main__':run()
