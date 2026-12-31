"""Re-run every first split using each original job and retain later failures without masking them."""
import gzip,json
from concurrent.futures import ProcessPoolExecutor
from . import campaign,edition,source

def play(index):
    job,old=source.registration(source.FOLDER/f'{index:04}.json.gz')
    ix,encoded=campaign.worker(job,campaign.DEFAULT,2000)
    row=json.loads(encoded);actions=old['actions']
    assert ix==index and row['determinism']['matched'] and row['audited_process_sha256']==campaign.receipt(row,job)
    assert row['actions'][:len(actions)]==actions
    sig=edition.interface_signature().state_sha256
    folder=source.HERE/'routes'/sig;folder.mkdir(parents=True,exist_ok=True)
    path=folder/f'{index:04}.json.gz'
    path.write_bytes(gzip.compress(encoded.encode(),mtime=0))
    return dict(index=index,seed=job['seed'],source_stop=len(actions),decisions=len(row['actions']),
                reason=row['reason'],cause=row['cause'],floor=row['engine_floor'],semantic=row['semantic_counts'],
                first_partial=(row['first_partial'] or {}).get('step'),first_semantic=(row['first_semantic'] or {}).get('step'),
                receipt=row['audited_process_sha256'],archive=campaign.files.sha(path))

def run():
    cases=campaign.files.read(source.HERE/'CLASSIFICATION.json')['initial_boss_splits']
    with ProcessPoolExecutor(3) as pool: cases=list(pool.map(play,cases))
    result=dict(signature=edition.interface_signature().state_sha256,cases=cases)
    campaign.files.write(source.HERE/'NATURAL.json',result)
    print([(r['index'],r['source_stop'],r['decisions'],r['reason'],r['cause']) for r in cases],flush=True)

if __name__=='__main__':
    run()
