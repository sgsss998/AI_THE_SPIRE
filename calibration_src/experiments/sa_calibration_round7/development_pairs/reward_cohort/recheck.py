"""Independently repeat complete games, retaining subsequent and residual issues after the targeted fixes."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from . import edition
from .capture import HERE
from ..v77 import campaign as runner
from ..rescore import score
from ... import campaign
import json
def one(job):
    _,data=runner.worker(job,edition.__name__,2000)
    end=score(json.loads(data))
    assert end['repeat']
    record=dict(job=job,result=end)
    campaign.write(HERE/'rechecks'/f'{job["index"]}.json',record)
    return record
def run():
    selected=[]
    for i in campaign.read(HERE/'GROUPS.json')['indices']:
        row=campaign.read(HERE/'cases'/f'{i}.json')
        if not row['owner']:continue
        items={int(x['attributes'][0]) for x in row['underlying'] if x['kind']=='RELIC' and 110+x['slot'] not in row['public_actions']}
        if items.intersection({15,31,69,106,171}):selected.append(row['job'])
    (HERE/'rechecks').mkdir(exist_ok=True)
    with ProcessPoolExecutor(2) as pool:results=list(pool.map(one,selected))
    totals=Counter((r['result']['reason'],r['result']['flagged']) for r in results)
    campaign.write(HERE/'RECHECKED.json',dict(signature=edition.interface_signature().state_sha256,total=len(results),cases=results,
                                               totals=[dict(reason=k[0],flagged=k[1],count=v) for k,v in totals.items()]))
    print(len(results),totals,flush=True)
if __name__=='__main__':run()
