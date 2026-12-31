from concurrent.futures import ProcessPoolExecutor
import gzip,json,sys
from ..registered_child_split_lifecycle import natural as baseline
from . import capture,candidate,paired
geometry=baseline.parent.geometry_for(candidate.runtime,candidate.base.geometry)
geometry.tail=candidate.base.geometry.tail
worker=baseline.parent.receipts.build(geometry)
def run(i):
    c,prefix=paired.inputs(i);idx,raw=worker(c['job'],candidate.__name__,2000);r=json.loads(raw)
    assert idx==i and r['determinism']['matched'] and baseline.campaign.receipt(r,c['job'])==r['audited_process_sha256']
    sig=candidate.interface_signature()
    with geometry.for_runtime(candidate):baseline.parent.receipts.verify_extra(r,geometry.describe(sig),baseline.parent.gate.verify_extra)
    folder=capture.HERE/'routes'/sig.state_sha256;folder.mkdir(parents=True,exist_ok=True)
    p=folder/f'{i:04}.json.gz';p.write_bytes(gzip.compress(raw.encode(),mtime=0))
    n=next((j for j,(a,b) in enumerate(zip(prefix,r['actions'])) if a!=b),min(len(prefix),len(r['actions'])))
    data=dict(index=i,old=len(prefix),same_prefix=n,actions=len(r['actions']),floor=r['engine_floor'],reason=r['reason'],gaps=r['cause'],first_partial=r['first_partial'],semantic=r['first_semantic'],route=capture.survey.d.sha(p))
    capture.survey.d.write(folder/f'{i:04}.json',data);print(i,n,len(prefix),len(r['actions']),r['engine_floor'],r['reason'],r['cause'],flush=True)
if __name__=='__main__':
    with ProcessPoolExecutor(2) as pool:list(pool.map(run,map(int,sys.argv[1:])))
