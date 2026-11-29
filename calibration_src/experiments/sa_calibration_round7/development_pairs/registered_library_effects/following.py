"""Recover the next physically distinct reward stop after this Library choice."""
import gzip
import json
from . import source,edition
from ..combined_hand_and_sear.campaign import run_job

def run():
    job=source.campaign.read(source.HERE/'SOURCE_3637.json')['job']
    _,blob=run_job(job,edition.__name__,2000);row=json.loads(blob);prefix=row['actions']
    assert row['reason']=='unsupported' and len(prefix)==391 and row['determinism']['matched']
    path=source.HERE/'RUN_3637.json.gz'
    path.write_bytes(gzip.compress(blob.encode() if isinstance(blob,str) else blob,mtime=0))
    e,s,f=source.city.replay(edition,job,prefix);frame=source.capture.capture.snapshot(e,f)
    source.campaign.write(source.HERE/'FOLLOWING.json',dict(seed=job['seed'],signature=edition.interface_signature().state_sha256,
        floor=row['engine_floor'],actions=len(prefix),cause=row['cause'],frame=frame,trace=source.campaign.sha(path)))
    print(row['engine_floor'],f.page,frame['relics'],frame['belt'],frame['physical'],flush=True)
if __name__=='__main__':run()
