import json,gzip,sys
from . import source,candidate
from ..registered_corpse_hand_selection import natural as old
from ..registered_family_candidate import campaign

def run(i):
    _,case=source.record(i);job=case['source_job'];geom=candidate.geometry;geom.tail=candidate.base.geometry.tail
    worker=old.baseline.parent.receipts.build(geom)
    ix,txt=worker(job,candidate.__name__,2000);r=json.loads(txt)
    assert ix==i and r['determinism']['matched'] and campaign.receipt(r,job)==r['audited_process_sha256']
    sig=candidate.interface_signature()
    with geom.for_runtime(candidate):
        old.baseline.parent.receipts.verify_extra(r,geom.describe(sig),old.baseline.parent.gate.verify_extra)
    path=source.HERE/'routes'/sig.state_sha256;path.mkdir(parents=True,exist_ok=True)
    f=path/f'{i:04}.json.gz';f.write_bytes(gzip.compress(txt.encode(),mtime=0))
    prefix=case['inputs'];same=next((i for i,(a,b) in enumerate(zip(r['actions'],prefix)) if a!=b),min(len(r['actions']),len(prefix)))
    res=dict(index=i,old=len(prefix),same_prefix=same,actions=len(r['actions']),floor=r['engine_floor'],reason=r['reason'],
             gaps=r['cause'],first_partial=r['first_partial'],semantic=r['first_semantic'],route=source.roster.d.sha(f))
    source.roster.d.write(f.with_suffix(''),res);print(i,res['old'],same,res['actions'],res['reason'],res['gaps'],flush=True)
if __name__=='__main__':
    for i in map(int,sys.argv[1:]):run(i)
