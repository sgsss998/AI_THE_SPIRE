"""Record the first and every incomplete public menu on a naturally ending historical route."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from importlib import import_module
from argparse import ArgumentParser
import json,gzip
from .. import campaign
from ..wall.verify import legal,step

def inspect(task):
    edition,row=task
    module=import_module(edition)
    e=module.make_engine();s=module.make_session(e);f=s.reset(row['seed'])
    findings=[]
    for i,action in enumerate(row['actions']):
        if f.policy_mask is None:
            v=f.state.vector
            findings.append(dict(index=i,reason=list(f.action_gaps),page=f.page,floor=v[3],
                                 legal=legal(f),action=action,selection=int(v[26]),potions=v[17:22]))
        f=step(s,f,action)
    assert len(findings)==row['incomplete_action_sets']
    assert f.done==(row['reason']=='loss') and f.state.vector[3]==row['engine_floor']
    return dict(seed=row['seed'],end=row['reason'],count=len(findings),findings=findings)

def run(edition):
    sig=import_module(edition).interface_signature()
    folder=campaign.HERE/'regression'/sig.state_sha256
    result=campaign.read(folder/'RESULT.json')
    assert result['archive_sha256']==campaign.sha(folder/'games.jsonl.gz')
    with gzip.open(folder/'games.jsonl.gz','rt') as f:
        partial=[r for l in f if (r:=json.loads(l))['incomplete_action_sets']]
    with ProcessPoolExecutor(2) as pool:
        cases=list(pool.map(inspect,[(edition,r) for r in partial]))
    kinds=Counter(gap for r in cases for step in r['findings'] for gap in step['reason'])
    campaign.write(folder/'PARTIAL_MENUS.json',dict(edition=edition,source=result['archive_sha256'],
                   cases=cases,flag_counts=dict(kinds),menus=sum(r['count'] for r in cases)))
    print(len(cases),sum(r['count'] for r in cases),kinds,flush=True)
if __name__=='__main__':
    p=ArgumentParser();p.add_argument('edition');run(p.parse_args().edition)
