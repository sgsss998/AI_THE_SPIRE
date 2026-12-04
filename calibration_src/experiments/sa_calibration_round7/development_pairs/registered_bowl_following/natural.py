"""Continue the unmodified registered policies and retain the next unresolved observation if present."""
import gzip,json
from . import edition,capture
from ..combined_hand_and_sear.campaign import run_job
def run(i):
    c=capture.campaign.read(capture.HERE/f'CASE_{i}.json')
    _,encoded=run_job(c['job'],edition.__name__,2000);r=json.loads(encoded)
    n=len(c['inputs']);assert r['determinism']['matched'] and r['actions'][:n]==c['inputs']
    assert len(r['actions'])>n and (not r['first_partial'] or r['first_partial']['step']>n)
    out=capture.HERE/f'ROUTE_{i}.json.gz';out.write_bytes(gzip.compress(encoded.encode(),mtime=0))
    report=dict(index=i,seed=c['job']['seed'],signature=edition.interface_signature().state_sha256,old_step=n,
        actions=len(r['actions']),floor=r['engine_floor'],outcome=r['reason'],page=r['page'],cause=r['cause'],
        incomplete=r['incomplete_action_sets'],archive=capture.campaign.sha(out))
    capture.campaign.write(capture.HERE/f'NATURAL_{i}.json',report);print(report,flush=True)
if __name__=='__main__':
    for i in (1096,2499):run(i)
