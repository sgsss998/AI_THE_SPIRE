"""Track first unplayable event and combat decisions in the persisted discovery and fixed cohorts."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import gzip,json
from ... import linked_treasures as release
from ...death_family.verify import deep,step,to
from .. import survey as disk
from ..last_stops import survey as prior
from silent_env.observation import schema
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
RELIC={v+1:k for k,v in schema()["enums"]["RelicId"].items()}
EV={v+1:k for k,v in schema()["enums"]["Event"].items()}

def manifests():
    for group in ('discovery-300-v14','discovery-300-v17'):
        for file in sorted((ROOT/'runs'/group).glob('shard-*.jsonl.gz')):
            yield group,file
    for version in ('reward_recovery','linked_treasures'):
        for p in (ROOT/'regression').glob('*/RESULT.json'):
            if disk.read(p)['edition'].endswith('.'+version):yield 'fixed-'+version,p.with_name('games.jsonl.gz')

def gather():
    items={}
    for group,file in manifests():
        for l in gzip.open(file):
            r=json.loads(l)
            if r['reason']!='unsupported' or r['page'] not in ('DELEGATED','EVENT_RESULT_UNVERIFIED'):continue
            key=(r['seed'],tuple(r['actions']));a=items.setdefault(key,dict(seed=r['seed'],actions=r['actions'],groups=[],cause=r['cause'],page=r['page']))
            a['groups'].append(group)
    return list(items.values())

def one(r):
    e,s,old=to(release,r['seed'],r['actions'][:-1]);f=step(s,old,r['actions'][-1]);v=f.state.vector
    data=dict(r,floor=int(v[3]),previous=old.page,previous_action=r['actions'][-1],task=e._raw.choice_metadata['selection']['task_name'],
              steps=f.engine_steps,legal=deep.allowed(f),screen=f.page,gaps=f.action_gaps,
              relics=[RELIC[int(x)] for x in v[32:112:2] if x],belt=v[17:22],event=EV.get(int(v[9])),vector_head=v[:32])
    if v[7]:
        data['physical']=prior.old.r3.ordinary.observer().inspect(e._source._env)
        data['underlying']=list(prior.deep.allowed(prior.page(s)._source))
    return data

def run():
    rows=gather()
    with ProcessPoolExecutor(2) as pool:return list(pool.map(one,rows))
if __name__=='__main__':
    rows=run();disk.write(HERE/'SURVEY.json',rows)
    print(Counter((r['screen'],r['task']) for r in rows if not r['legal']))
    for r in rows:
        if not r['legal'] and (r['task'] is None or r['task'] not in ('FORETHOUGHT','LIQUID_MEMORIES_POTION','NIGHTMARE')):
            print(r['seed'],r['screen'],r['task'],r['event'],r['relics'],r.get('physical',{}).get('physical_order'),[(a['id'],a['hp'],a['powers']) for a in r.get('physical',{}).get('rows',())])
