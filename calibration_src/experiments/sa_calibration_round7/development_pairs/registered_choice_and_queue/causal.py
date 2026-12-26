"""Repeat the actual registered games on one edition and retain first failures as well as natural ends."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import gzip,json
from ..development_census import census
from ..registered_discovery_repairs.exceptions import classify
from . import campaign,edition

INDICES=(2069,2484,2601,3311,2076,4741,738,1552,2207,4656,1504,4985,5562,3064,4556)
def play(task):
    job,sig=task
    path=campaign.HERE/'routes'/sig/f'{job["index"]:04}.json.gz'
    path.parent.mkdir(parents=True,exist_ok=True)
    if not path.is_file():
        i,encoded=campaign.worker(job,campaign.DEFAULT,2000)
        row=json.loads(encoded)
        assert i==job['index'] and row['seed']==job['seed'] and row['determinism']['matched']
        assert campaign.receipt(row,job)==row['audited_process_sha256']
        record=dict(signature=sig,job=job,registry=census.MANIFEST,row=row)
        tmp=path.with_suffix('.pending')
        tmp.write_bytes(gzip.compress(json.dumps(record,separators=(',',':')).encode(),mtime=0))
        tmp.replace(path)
    data=json.loads(gzip.decompress(path.read_bytes()))
    row=data['row']
    assert data['signature']==sig and data['job']==job and data['registry']==census.MANIFEST
    assert row['determinism']['matched'] and campaign.receipt(row,job)==row['audited_process_sha256']
    return dict(index=job['index'],seed=job['seed'],decisions=len(row['actions']),floor=row['engine_floor'],outcome=row['reason'],
                flags=classify(row),first_omission=row['first_partial'],first_semantic=row['first_semantic'],sha256=campaign.files.sha(path))
def main():
    registry=census.FOLDER/'manifest.json'
    assert campaign.files.sha(registry)==census.MANIFEST
    jobs=campaign.files.read(registry)['jobs']
    signature=edition.interface_signature().state_sha256
    with ProcessPoolExecutor(2) as pool:
        rows=list(pool.map(play,[(jobs[i],signature) for i in INDICES]))
    assert rows[0]['decisions']>=591 and all(not r['first_semantic'] for r in rows if r['index'] in (4985,5562))
    result=dict(signature=signature,source_manifest=census.MANIFEST,rows=rows,counts=dict(Counter('+'.join(r['flags']) or 'clean_natural' for r in rows)))
    campaign.files.write(campaign.HERE/'CAUSAL.json',result)
    print(signature,result['counts'],flush=True)
if __name__=='__main__':main()
