"""Run each original fixed policy through termination or the next independent boundary."""
from concurrent.futures import ProcessPoolExecutor
import gzip,json,sys
from ..registered_death_lifecycle import natural as parent
from ..registered_family_candidate import campaign
from . import candidate,source
geometry=parent.geometry_for(candidate.runtime,candidate.base.geometry);geometry.tail=candidate.base.geometry.tail
worker=parent.receipts.build(geometry)
def play(i):
    d=source.survey.campaign
    entry=next(x for x in d.read(source.survey.HERE/'SOURCE_52.json')['cases'] if x['index']==i)
    index,raw=worker(entry['job'],candidate.__name__,2000);r=json.loads(raw);prefix=source.capture.recover(entry)
    assert index==i and r['determinism']['matched'] and campaign.receipt(r,entry['job'])==r['audited_process_sha256']
    sig=candidate.interface_signature()
    with geometry.for_runtime(candidate):parent.receipts.verify_extra(r,geometry.describe(sig),parent.gate.verify_extra)
    path=source.HERE/'routes'/sig.state_sha256;path.mkdir(parents=True,exist_ok=True)
    data=path/f'{i:04}.json.gz';data.write_bytes(gzip.compress(raw.encode(),mtime=0))
    matched=next((j for j,(a,b) in enumerate(zip(r['actions'],prefix)) if a!=b),min(len(r['actions']),len(prefix)))
    out=dict(index=i,old=len(prefix),same_prefix=matched,actions=len(r['actions']),floor=r['engine_floor'],reason=r['reason'],gaps=r['cause'],first_partial=r['first_partial'],semantic=r['first_semantic'],route=d.sha(data))
    d.write(path/f'{i:04}.json',out);print(i,out['old'],matched,out['actions'],out['reason'],out['gaps'],flush=True)
if __name__=='__main__':
    with ProcessPoolExecutor(2) as pool:list(pool.map(play,map(int,sys.argv[1:]) if len(sys.argv)>1 else source.IDS))
