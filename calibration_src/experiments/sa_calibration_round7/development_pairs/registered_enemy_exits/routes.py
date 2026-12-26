"""Continue each directly implicated case with the registered policy and process RNG."""
import gzip,json,sys
from . import source,edition
from ..combined_hand_and_sear.campaign import run_job
TARGETS=(1114,2261,2687,3086,4066,4759)
def run(i):
    job,old,row=source.register()[i];key=edition.interface_signature().state_sha256
    p=source.HERE/'routes';p.mkdir(exist_ok=True);summary=p/f'{i}.json';archive=p/f'{i}.json.gz'
    if summary.is_file() and archive.is_file():
        s=source.campaign.read(summary)
        if s['signature']==key and s['archive']==source.campaign.sha(archive):return
    _,payload=run_job(job,edition.__name__,2000);r=json.loads(payload)
    n=len(old['actions']);a=r['actions'];changed=next((j for j,(u,v) in enumerate(zip(old['actions'],a)) if u!=v),None)
    assert r['determinism']['matched']
    archive.write_bytes(gzip.compress(payload.encode() if isinstance(payload,str) else payload,mtime=0))
    s=dict(index=i,signature=key,job=job,previous=row['trace'],old=n,actions=len(a),first_changed_input=changed,
        continued=len(a)>n and a[:n]==old['actions'],floor=r['engine_floor'],reason=r['reason'],page=r['page'],cause=r['cause'],
        incomplete=r['incomplete_action_sets'],first_partial=r['first_partial'],repeat=r['determinism'],archive=source.campaign.sha(archive))
    source.campaign.write(summary,s)
    print(i,n,len(a),s['continued'],s['floor'],s['reason'],s['cause'],s['incomplete'],flush=True)
if __name__=='__main__':
    for i in map(int,sys.argv[1:]) if sys.argv[1:] else TARGETS:run(i)
