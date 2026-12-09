"""Replay the original registered policy job using its seed and process words, then verify the route."""
import gzip,json
from . import candidate
from pathlib import Path
from ..registered_secret_fungus.source import HERE as OLD
HERE=Path(__file__).resolve().parent
from ..registered_corpse_hand_selection import natural as prior
from ..registered_round25_fungus import receipts
from ..registered_remaining_deaths.capture import d
def run():
    case=d.read(OLD/'CASE_9111.json');geom=candidate.geometry
    worker=receipts.build(geom)
    index,raw=worker(case['job'],candidate.__name__,2000);r=json.loads(raw)
    assert index==9111 and r['determinism']['matched'] and prior.baseline.campaign.receipt(r,case['job'])==r['audited_process_sha256']
    with geom.for_runtime(candidate):
        receipts.verify_extra(r,geom.describe(candidate.interface_signature()),prior.baseline.parent.gate.verify_extra)
    assert r['actions'][:116]==case['actions'] and r['actions'][116]==170
    route=HERE/'REGISTERED_9111.json.gz';route.write_bytes(gzip.compress(raw.encode(),mtime=0))
    first=r.get('first_partial')
    res=dict(index=index,model_signature=candidate.interface_signature().state_sha256,old_steps=116,advanced_by=len(r['actions'])-116,
             steps=len(r['actions']),floor=r['engine_floor'],reason=r['reason'],cause=r['cause'],first_partial=first,
             first_semantic=r['first_semantic'],sha256=d.sha(route))
    d.write(HERE/'RECHECK.json',res);print(res['steps'],res['floor'],res['reason'],res['cause'])
if __name__=='__main__':run()
