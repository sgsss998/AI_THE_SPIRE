"""Replay the registered policy from its original process state and archive the first new stop."""
import json,gzip
from . import source,edition
from ..combined_hand_and_sear.campaign import run_job
def run():
    job,old=source.inputs();_,payload=run_job(job,edition.__name__,2500);r=json.loads(payload)
    assert r['determinism']['matched'] and r['actions'][:len(old)]==old and len(r['actions'])>len(old)
    p=source.HERE/'ROUTE.json.gz';p.write_bytes(gzip.compress(payload.encode() if isinstance(payload,str) else payload,mtime=0))
    doc=dict(signature=edition.interface_signature().state_sha256,original=source.campaign.sha(source.bell.HERE/'ROUTE_4151.json.gz'),old=len(old),
        actions=len(r['actions']),seed=job['seed'],process=job['process_rng'],page=r['page'],reason=r['reason'],cause=r['cause'],floor=r['engine_floor'],
        first_partial=r['first_partial'],incomplete=r['incomplete_action_sets'],determinism=r['determinism'],archive=source.campaign.sha(p))
    print(doc,flush=True);source.campaign.write(source.HERE/'NATURAL.json',doc)
    if r['stop']:source.campaign.write(source.HERE/'NEXT.json',dict(signature=doc['signature'],stop=r['stop'],original=doc['archive']))
if __name__=='__main__':run()
