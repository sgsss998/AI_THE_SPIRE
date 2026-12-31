"""Retain the first new decision after the split that still needs a physical witness."""
import gzip,json
from . import source,edition
from ..following_combat.capture import replay,step
def run():
    job=source.campaign.read(source.HERE/'INPUT_1034.json')['job']
    r=json.loads(gzip.decompress((source.HERE/'ROUTE_1034.json.gz').read_bytes()))
    e,s,f=replay(edition,job,r['actions'][:-1])
    before=source.old.snap(e,f)
    f=step(s,f,r['actions'][-1]);after=source.old.snap(e,f)
    info=dict(seed=job['seed'],action=r['actions'][-1],before=before,after=after,
              prefix=r['actions'],signature=edition.interface_signature().state_sha256)
    source.campaign.write(source.HERE/'UNRESOLVED_1034.json',json.loads(json.dumps(info,default=dict)))
    for b in (before,after):
        print(b['rows']['input'],b['rows']['queue'],b['rows']['physical_order'],b['resources'],b['rows']['rows'],b['selection'],b['physical_actions'],flush=True)
if __name__=='__main__':run()
