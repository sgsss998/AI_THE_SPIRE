"""Record both the old policy decision prefix and any first difference after introducing native waiting."""
import gzip,json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from . import campaign,edition
from ..registered_liquid_return_family import source

def play(i):
    job,old=source.original.registration(source.original.FOLDER/f'{i:04}.json.gz')
    idx,encoded=campaign.worker(job,campaign.DEFAULT,2000);r=json.loads(encoded)
    assert idx==i and r['determinism']['matched'] and campaign.receipt(r,job)==r['audited_process_sha256']
    expected=old['actions'];actions=r['actions'];first=next((j for j,(a,b) in enumerate(zip(actions,expected)) if a!=b),None)
    sig=edition.interface_signature().state_sha256;p=Path(__file__).parent/'routes'/sig;p.mkdir(parents=True,exist_ok=True);path=p/f'{i:04}.json.gz'
    path.write_bytes(gzip.compress(encoded.encode(),mtime=0))
    return dict(index=i,old=len(expected),steps=len(actions),floor=r['engine_floor'],reason=r['reason'],cause=r['cause'],semantic=r['semantic_counts'],
                different_prefix=first,first_partial=(r['first_partial'] or {}).get('step'),first_semantic=(r['first_semantic'] or {}).get('step'),
                waits=actions.count(223),receipt=r['audited_process_sha256'],archive=source.files.sha(path))
if __name__=='__main__':
    with ProcessPoolExecutor(2) as pool:cases=list(pool.map(play,source.cases()))
    source.files.write(Path(__file__).with_name('NATURAL.json'),dict(signature=edition.interface_signature().state_sha256,cases=cases))
    print(cases)
