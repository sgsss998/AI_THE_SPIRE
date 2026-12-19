import gzip,json,sys
from . import source,edition
from ..combined_hand_and_sear.campaign import run_job

def run(i,base=False):
    job,old,sha=source.job_trace(i);module=source.old_wheel if base else edition
    _,payload=run_job(job,module.__name__,2500);r=json.loads(payload);doc=source.campaign.read(source.HERE/f'SOURCE_{i}.json')
    pos=doc['start']['after'];assert r['actions'][:pos]==old[:pos] and r['determinism']['matched']
    assert r['actions'][pos:pos+3]==[110,110,110]
    assert len(r['actions'])>len(old)+2
    prefix='OLD_WHEEL' if base else 'NATURAL';file=source.HERE/f'{prefix}_{i}.json.gz';file.write_bytes(gzip.compress(payload.encode(),mtime=0))
    result=dict(signature=module.interface_signature().state_sha256,source=sha,registered=len(old),prefix=pos,seed=job['seed'],steps=len(r['actions']),
        floor=r['engine_floor'],page=r['page'],reason=r['reason'],cause=r['cause'],archive=source.campaign.sha(file),gaps=r['incomplete_action_sets'],
        gap_counts=r['action_gap_counts'],first_partial=r['first_partial'],repeat=r['determinism'],next=r['stop'])
    source.campaign.write(source.HERE/f'{prefix}_{i}.json',result);print(prefix,i,result['steps'],result['floor'],result['reason'],result['gaps'],flush=True)
if __name__=='__main__':
    for arg in sys.argv[1:]:run(int(arg.lstrip('o')),arg.startswith('o'))
