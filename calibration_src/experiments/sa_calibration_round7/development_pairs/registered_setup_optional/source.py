"""Reproduce the complete registered action prefix up to its first unsupported menu."""
import gzip
import json
from pathlib import Path
from ... import campaign
from ..registered_reward_and_descendants import recheck,edition as parent
from ..following_combat.capture import replay,step,legal
from ..joint_death_cases.source import snap

HERE=Path(__file__).resolve().parent
CASES=(738,1552,2207,4656,1504)

def case(i):
    registration=next(c for c in recheck.registration() if c['job']['index']==i)
    report=campaign.read(recheck.HERE/'RECHECK.json')
    row=next(c for c in report['cases'] if c['index']==i)
    route=recheck.HERE/'routes'/report['signature']/f'{i:04}.json.gz'
    assert campaign.sha(route)==row['trace']
    full=json.loads(gzip.decompress(route.read_bytes()))
    return registration['job'],row,full['actions']

def run(i):
    job,row,actions=case(i)
    e,s,f=replay(parent,job,actions[:-1])
    before=snap(e,f)
    assert actions[-1] in legal(f)
    f=step(s,f,actions[-1])
    after=snap(e,f)
    assert not legal(f) and f.page==row['page'] and f.action_gaps
    data=dict(index=i,job=job,source=row['trace'],parent_signature=row['signature'],prefix=actions,before=before,after=after)
    campaign.write(HERE/f'CASE_{i}.json',json.loads(json.dumps(data,default=dict)))
    print(i,'last',actions[-1],f.page,'gaps',f.action_gaps,'enemies',
          [(w['id'],w['hp'],w['max']) for w in after['rows']['rows']],
          'potions',after['belt'],'hand',[(after['cards'][c[0]-1],*c[1:5]) for c in after['piles'][0]],
          'selection',after['selection'],'queue',after['rows']['queue'],flush=True)
if __name__=='__main__':
    for c in CASES:run(c)
