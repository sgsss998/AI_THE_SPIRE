from . import edition,geometry,source
from ..calibrated_worker import build
from ... import campaign
import gzip,json

def run():
    job,old=source.inputs()
    index,encoded=build(geometry)(job,edition.__name__,2000);r=json.loads(encoded)
    assert r['determinism']['matched'] and index==2069 and r['actions'][:len(old)]==old
    assert len(r['actions'])>len(old)
    ar=source.HERE/'ROUTE.json.gz';ar.write_bytes(gzip.compress(encoded.encode(),mtime=0))
    out=dict(signature=edition.interface_signature().state_sha256,index=index,reason=r['reason'],cause=r['cause'],
             floor=r['engine_floor'],decisions=len(r['actions']),old_stop=len(old),partial=r['incomplete_action_sets'],
             semantics=r['semantic_counts'],first=r['first_partial'],archive=campaign.sha(ar))
    campaign.write(source.HERE/'NATURAL.json',out)
    print(index,out['decisions'],out['floor'],out['reason'],out['partial'],out['cause'],flush=True)
if __name__=='__main__':run()
