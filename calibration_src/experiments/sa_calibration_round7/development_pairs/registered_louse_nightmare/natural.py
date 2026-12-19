"""Replay the full registered fixed-strategy game twice and compare its old prefix."""
import gzip,json
from . import candidate,source
from .native_audit import HERE,sha
from ..registered_wing_and_split import run as previous
def run():
    job,actions=source.case();idx,payload=previous.suite(candidate.__name__).campaign.worker(job,candidate.__name__,2000)
    d=json.loads(payload);assert idx==9266 and d['determinism']['matched'] and d['actions'][:len(actions)]==actions
    path=HERE/'ROUTE_9266.json.gz';path.write_bytes(gzip.compress(payload.encode(),mtime=0))
    result=dict(signature=candidate.interface_signature().state_sha256,route=sha(path),index=idx,seed=job['seed'],old=len(actions),actions=len(d['actions']),
                floor=d['engine_floor'],end=d['reason'],cause=d['cause'],first_partial=d['first_partial'],first_semantic=d['first_semantic'])
    (HERE/'ROUTE.json').write_text(json.dumps(result,indent=2)+'\n');print(result['actions'],result['floor'],result['end'],result['cause'],flush=True)
if __name__=='__main__':run()
