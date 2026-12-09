import gzip,json
from . import source,edition
from ..combined_hand_and_sear.campaign import run_job

def run(i):
    job,old,file=source.inputs(i);_,raw=run_job(job,edition.__name__,2500);result=json.loads(raw)
    unchanged=('actions','reason','page','engine_floor','cause','incomplete_action_sets','action_gap_counts')
    assert result['determinism']['matched'] and all(result[name]==old[name] for name in unchanged)
    assert result['first_semantic'] is None and not result['semantic_counts'] and old['first_semantic']
    dest=source.HERE/f'ROUTE_{i}.json.gz';dest.write_bytes(gzip.compress(raw.encode(),mtime=0))
    out=dict(signature=edition.interface_signature().state_sha256,archived=source.campaign.sha(file),original_trace=old['trace_sha256'],new=source.campaign.sha(dest),
             seed=job['seed'],actions=len(result['actions']),floor=result['engine_floor'],reason=result['reason'],gaps=result['incomplete_action_sets'],
             before=old['semantic_counts'],after=result['semantic_counts'],repeat=result['determinism'])
    source.campaign.write(source.HERE/f'NATURAL_{i}.json',out);print(i,out['actions'],out['floor'],out['reason'],out['gaps'],flush=True)
if __name__=='__main__':
    for i in source.CASES:run(i)
