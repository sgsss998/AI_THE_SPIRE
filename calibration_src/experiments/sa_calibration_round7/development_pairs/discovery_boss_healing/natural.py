import gzip,json
from . import edition
from .sources import HERE,cases,campaign
from ..joint_discovery_replay import campaign as parent

def run():
    results=[]
    for case in cases():
        job=case['job'];index=case['index']
        _,payload=parent.run_job(job,edition.__name__,2000)
        result=json.loads(payload);actions=result['actions']
        assert actions[:len(case['prefix'])]==case['prefix'] and len(actions)>len(case['prefix'])
        assert result['determinism']['matched'] and result['determinism']['repeat_trace_sha256']==result['trace_sha256']
        archive=HERE/f'route-{index}.json.gz'
        archive.write_bytes(gzip.compress(payload.encode(),mtime=0))
        row=dict(index=index,seed=job['seed'],original_stop=len(case['prefix']),actions=len(actions),new_actions=len(actions)-len(case['prefix']),
            floor=result['engine_floor'],outcome=result['reason'],page=result['page'],cause=result['cause'],incomplete=result['incomplete_action_sets'],
            trace=result['trace_sha256'],actions_archive=archive.name,source_hash=campaign.sha(archive))
        results.append(row);print(row,flush=True)
        campaign.write(HERE/'ROUTES.json',dict(signature=edition.interface_signature().state_sha256,cases=results))
if __name__=='__main__':run()
