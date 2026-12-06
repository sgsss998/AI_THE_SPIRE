"""Run and independently repeat the frozen assignment for each of the 32 original first decisions."""
from concurrent.futures import ProcessPoolExecutor
import gzip,json,sys
from ..registered_hand_bottle_rules.bark.receipts import build
from ..registered_retail_convergence.coordinator import receipt
from . import edition,geometry,source

def one(c):
    j=c['job'];idx=c['index'];i,encoded=build(geometry)(j,edition.__name__,2000);r=json.loads(encoded)
    assert i==idx and r['determinism']['matched'] and r['audited_process_sha256']==receipt(r,j)
    e,s,f=source.hand.replay(edition,j,c['prefix']);signed=edition.interface_signature().state_sha256
    folder=source.HERE/'replays'/signed;folder.mkdir(parents=True,exist_ok=True)
    p=folder/f'ROUTE_{idx}.json.gz';p.write_bytes(gzip.compress(encoded.encode(),mtime=0))
    d=dict(index=idx,job=j,signature=signed,original=c['source_route'],route=source.files.sha(p),process_receipt=receipt(r,j),
        first=source.hand.legal(f),first_gaps=list(f.action_gaps),same_old_prefix=r['actions'][:len(c['prefix'])]==c['prefix'],steps=len(r['actions']),
        reason=r['reason'],cause=r['cause'],counts=r['semantic_counts'],first_partial=r['first_partial'],first_semantic=r['first_semantic'],incomplete=r['incomplete_action_sets'])
    source.files.write(folder/f'NATURAL_{idx}.json',d);print(idx,d['reason'],d['incomplete'],d['counts'],flush=True)
if __name__=='__main__':
    c=source.listed();jobs=[c[int(i)] for i in sys.argv[1:]] if sys.argv[1:] else list(c.values())
    with ProcessPoolExecutor(max_workers=2) as p:list(p.map(one,jobs))
