from pathlib import Path
import gzip,json
from experiments.sa_calibration_round7.development_pairs.registered_wing_and_split import run
from experiments.sa_calibration_round7.development_pairs.registered_crown_bowl_claim import edition
from .capture import OUT,JOB
def replay():
    q=run.suite(edition.__name__)
    idx,raw=q.campaign.worker(JOB,edition.__name__,2000);r=json.loads(raw);old=json.loads((OUT/'INPUTS.json').read_bytes())
    matched=r['actions'][:len(old['recorded_prefix'])]==old['recorded_prefix']
    assert idx==322 and matched and r['determinism']['matched']
    p=OUT/'ROUTE_322.json.gz';p.write_bytes(gzip.compress(raw.encode(),mtime=0))
    s=dict(signature=edition.interface_signature().state_sha256,prior=old['edition'],old_inputs=len(old['recorded_prefix']),
           actions=len(r['actions']),floor=r['engine_floor'],reason=r['reason'],cause=r['cause'],first_partial=r['first_partial'],
           first_semantic=r['first_semantic'],native_actions=r['actions'][300:310],matching_prefix=matched,route=q.campaign.files.sha(p))
    (OUT/'NATURAL.json').write_text(json.dumps(s,indent=2)+'\n')
    print(s)

if __name__=='__main__':replay()
