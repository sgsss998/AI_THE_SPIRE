"""Run the registered policy through the same 2651 prefix and check the signed route."""
import gzip,json
from types import SimpleNamespace
from . import source,edition

def run():
    prev=source.previous
    data=source.source();identity=data['identity'];job=identity['job']
    worker=prev.suite(edition.__name__).campaign.worker
    index,record=worker(job,edition.__name__,2000)
    row=json.loads(record)
    assert index==2651 and row['actions'][:len(data['row']['actions'])]==data['row']['actions']
    assert row['determinism']['matched']
    case=dict(index=index,edition=edition.interface_signature().state_sha256,old_steps=len(data['row']['actions']),
              new_steps=len(row['actions']),reason=row['reason'],floor=row['engine_floor'],gaps=row['cause'],
              first=row['first_partial'],semantic=row['first_semantic'],next_action=row['actions'][len(data['row']['actions'])])
    blob=source.HERE/'ROUTE_2651.json.gz';blob.write_bytes(gzip.compress(record.encode(),mtime=0))
    prev.harness.base.old.previous.shared.files.write(source.HERE/'NATURAL.json',case)
    print(case,flush=True)
if __name__=='__main__':run()
