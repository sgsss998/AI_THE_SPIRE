"""Continue each immutable registered strategy and replay its entire trajectory twice."""
import gzip,json
from . import source,edition
from ..combined_hand_and_sear.campaign import run_job

def run(i):
    case=source.record(i);job=case['job']
    _,payload=run_job(job,edition.__name__,2000)
    result=json.loads(payload)
    actions=result['actions']
    assert result['determinism']['matched'] and actions[:len(case['inputs'])]==case['inputs']
    assert len(actions)>len(case['inputs']),(i,result['page'],result['reason'])
    route=source.HERE/f'ROUTE_{i}.json.gz'
    route.write_bytes(gzip.compress(payload.encode() if isinstance(payload,str) else payload,mtime=0))
    summary=dict(index=i,signature=edition.interface_signature().state_sha256,seed=job['seed'],source=source.campaign.sha(source.SOURCE/'cases'/f'{i}.json'),
        registered=len(case['inputs']),actions=len(actions),floor=result['engine_floor'],result=result['reason'],cause=result['cause'],
        page=result['page'],partial=result['incomplete_action_sets'],first_partial=result['first_partial'],repeat=result['determinism'],archive=source.campaign.sha(route))
    source.campaign.write(source.HERE/f'NATURAL_{i}.json',summary)
    print(i,summary['actions'],summary['floor'],summary['result'],summary['page'],summary['partial'],flush=True)
if __name__=='__main__':
    for i in source.CASES:run(i)
