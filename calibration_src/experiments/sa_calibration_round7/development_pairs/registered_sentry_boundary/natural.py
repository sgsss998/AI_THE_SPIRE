"""Continue the original job and retain all new issues discovered further down the same route."""
import gzip
import json
from . import campaign, edition, source

def run():
    job, actions = source.inputs()
    index, encoded = campaign.worker(job,campaign.DEFAULT,2000)
    row=json.loads(encoded)
    path=source.HERE/'ROUTE_2076.json.gz'
    path.write_bytes(gzip.compress(encoded.encode(),mtime=0))
    result = dict(signature=edition.interface_signature().state_sha256,index=index,source_steps=len(actions),
                  matched_prefix=row['actions'][:len(actions)]==actions,decisions=len(row['actions']),
                  floor=row['engine_floor'],reason=row['reason'],cause=row['cause'],semantic=row['semantic_counts'],
                  repeat=row['determinism']['matched'],receipt=row['audited_process_sha256']==campaign.receipt(row,job),
                  first_partial=row['first_partial'],first_semantic=row['first_semantic'],archive=source.campaign.sha(path))
    source.campaign.write(source.HERE/'NATURAL.json',result)
    print({k:result[k] for k in ('index','matched_prefix','floor','decisions','reason','cause','semantic')},flush=True)
    assert result['repeat'] and result['receipt'] and result['matched_prefix'] and len(row['actions'])>len(actions)

if __name__=='__main__':
    run()
