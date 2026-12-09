"""Continue each fixed development policy to its next real stop, retaining the complete input sequence."""
import gzip,json
from ..combined_hand_and_sear.campaign import run_job
from . import capture,edition

def run(i):
    case=capture.campaign.read(capture.HERE/f'CASE_{i}.json')
    _,blob=run_job(case['job'],edition.__name__,2000)
    result=json.loads(blob)
    assert result['determinism']['matched'] and result['trace_sha256']==result['determinism']['repeat_trace_sha256']
    n=len(case['actions'])
    assert result['actions'][:n]==case['actions'] and len(result['actions'])>n and result['actions'][n]==110
    archive=capture.HERE/f'route-{i}.json.gz';archive.write_bytes(gzip.compress(blob if isinstance(blob,bytes) else blob.encode(),mtime=0))
    print(i,result['reason'],result['summary_floor'],len(result['actions']),result['incomplete_action_sets'],flush=True)

if __name__=='__main__':
    import sys
    for i in sys.argv[1:]:run(int(i))
