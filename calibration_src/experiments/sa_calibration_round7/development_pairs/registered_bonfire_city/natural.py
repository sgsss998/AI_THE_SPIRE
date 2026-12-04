import gzip,json
from . import source,edition
from ..combined_hand_and_sear.campaign import run_job
def run():
    c=source.source();_,payload=run_job(c['job'],edition.__name__,2500);r=json.loads(payload);old=c['actions']
    assert r['determinism']['matched'] and r['actions'][:len(old)]==old and len(r['actions'])>len(old)
    file=source.HERE/'ROUTE.json.gz';file.write_bytes(gzip.compress(payload.encode(),mtime=0))
    out=dict(signature=edition.interface_signature().state_sha256,case=source.campaign.sha(source.HERE/'CASE.json'),archive=source.campaign.sha(file),
        old=len(old),steps=len(r['actions']),floor=r['engine_floor'],reason=r['reason'],page=r['page'],cause=r['cause'],gaps=r['incomplete_action_sets'],
        first_partial=r['first_partial'],counts=r['action_gap_counts'],semantic=r['semantic_counts'],next=r['stop'],repeat=r['determinism'])
    source.campaign.write(source.HERE/'NATURAL.json',out);print(out['steps'],out['floor'],out['reason'],out['gaps'],flush=True)
if __name__=='__main__':run()
