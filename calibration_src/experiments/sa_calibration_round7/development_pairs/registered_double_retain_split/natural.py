from pathlib import Path
import gzip,json
from ..registered_wing_and_split import run as driver
from . import candidate
HERE=Path(__file__).resolve().parent
def run():
    c=json.loads((HERE/'CASE_282.json').read_bytes())
    prev=json.load(gzip.open(HERE/'BASELINE_282.json.gz'))
    i,data=driver.suite(candidate.__name__).campaign.worker(c['job'],candidate.__name__,2000)
    result=json.loads(data)
    assert i==282 and result['determinism']['matched'] and result['actions'][:244]==prev['actions'] and len(result['actions'])>244
    packed=HERE/'RECHECK_ROUTE.json.gz';packed.write_bytes(gzip.compress(data.encode(),mtime=0))
    doc=dict(signature=candidate.interface_signature().state_sha256,baseline=len(prev['actions']),new=len(result['actions']),floor=result['engine_floor'],
        reason=result['reason'],cause=result['cause'],first_partial=result['first_partial'],first_semantic=result['first_semantic'],determinism=result['determinism'])
    (HERE/'RECHECK.json').write_text(json.dumps(doc,indent=2)+'\n')
    print({k:doc[k] for k in ('new','floor','reason','cause','first_partial','first_semantic')},flush=True)
if __name__=='__main__':run()
