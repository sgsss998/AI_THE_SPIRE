import gzip,json
from . import edition,capture
from ..combined_hand_and_sear.campaign import run_job

def run(i):
    case=capture.campaign.read(capture.HERE/f'INPUT_{i}.json')
    _,blob=run_job(case['job'],edition.__name__,2000);report=json.loads(blob)
    actions=report['actions'];before=case['inputs']
    assert report['determinism']['matched'] and actions[:len(before)]==before and len(actions)>len(before)
    dest=capture.HERE/f'ROUTE_{i}.json.gz'
    dest.write_bytes(gzip.compress(blob.encode(),mtime=0))
    result=dict(index=i,signature=edition.interface_signature().state_sha256,seed=case['job']['seed'],old_inputs=len(before),
        inputs=len(actions),floor=report['engine_floor'],result=report['reason'],gaps=report['cause'],
        incomplete=report['incomplete_action_sets'],trace=capture.campaign.sha(dest))
    capture.campaign.write(capture.HERE/f'NATURAL_{i}.json',result)
    print(result,flush=True)
if __name__=='__main__':
    import sys
    for i in map(int,sys.argv[1:]) if sys.argv[1:] else (1096,2499,3588):run(i)
