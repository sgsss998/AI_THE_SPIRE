"""Publish a complete signed plan, then follow it from the original main menu."""
import gzip,json
from . import native,source,edition
from ..combined_hand_and_sear import campaign as runner

def run(i):
    job,r,_=source.inputs(i);p=source.HERE;dest=p/f'full_{i}';dest.mkdir(exist_ok=True)
    route=p/f'ROUTE_{i}.json.gz'
    with runner.geometry.for_runtime(edition),runner.geometry.using(edition.interface_signature()):
        e,s,f=source.replay(edition,job,[]);rows=[]
        for aid in json.load(gzip.open(route,'rt'))['actions']:
            before=source.snapshot(e,f);f=source.step(s,f,aid)
            rows.append(dict(before=before,action=aid,after=source.snapshot(e,f)))
        assert f.done
    assert not (dest/'PLAN.json').exists()
    source.campaign.write(dest/'PLAN.json',dict(index=i,signature=edition.interface_signature().state_sha256,seed=job['seed'],
        job=job,inputs=source.campaign.sha(route),rows=rows))
    native.run(i,dest)
if __name__=='__main__':run(4985)
