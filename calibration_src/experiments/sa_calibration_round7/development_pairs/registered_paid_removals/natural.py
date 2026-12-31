import gzip,json,sys
from . import source,edition
from ..combined_hand_and_sear.campaign import run_job

def run(i):
    src=source.case(i);old=src['actions'];job=src['job'];_,out=run_job(job,edition.__name__,2500);data=json.loads(out)
    assert data['determinism']['matched'] and data['actions'][:len(old)]==old and len(data['actions'])>len(old),(i,data['reason'],data['cause'],data['actions'][-4:])
    p=source.HERE/f'ROUTE_{i}.json.gz';p.write_bytes(gzip.compress(out.encode(),mtime=0))
    info=dict(signature=edition.interface_signature().state_sha256,case=source.campaign.sha(source.HERE/f'SOURCE_{i}.json'),archive=source.campaign.sha(p),
              seed=job['seed'],old=len(old),actions=len(data['actions']),floor=data['engine_floor'],reason=data['reason'],page=data['page'],cause=data['cause'],
              gaps=data['incomplete_action_sets'],first_partial=data['first_partial'],repeat=data['determinism'])
    source.campaign.write(source.HERE/f'NATURAL_{i}.json',info);print(i,info['actions'],info['floor'],info['reason'],info['gaps'],flush=True)
if __name__=='__main__':
    for i in map(int,sys.argv[1:]) if len(sys.argv)>1 else source.CASES:run(i)
