"""Continue both historical policies from Neow through the newly available combat choices."""
import gzip,json
from . import source,edition
from ..combined_hand_and_sear.campaign import run_job

def run(index):
    old=source.campaign.read(source.old.HERE/f'CASE_{index}.json')
    job=old['job']
    _,result=run_job(job,edition.__name__,2000)
    row=json.loads(result)
    prefix=old['prefix']
    assert row['determinism']['matched'] and row['actions'][:len(prefix)]==prefix
    assert len(row['actions'])>len(prefix)
    out=source.HERE/f'ROUTE_{index}.json.gz'
    out.write_bytes(gzip.compress(json.dumps(row,separators=(',',':')).encode(),mtime=0))
    item=dict(index=index,seed=job['seed'],before=len(prefix),after=len(row['actions']),
              maximum_floor=row['engine_floor'],new_outcome=row['reason'],new_page=row['page'],
              next_cause=row['cause'],remaining_partial=row['incomplete_action_sets'],trace=row['trace_sha256'],
              archive=source.campaign.sha(out),version=edition.interface_signature().state_sha256)
    source.campaign.write(source.HERE/f'NATURAL_{index}.json',item)
    print(item,flush=True)
if __name__=='__main__':
    for i in (759,1034):run(i)
