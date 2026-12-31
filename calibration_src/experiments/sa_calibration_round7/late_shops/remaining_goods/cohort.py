"""Replay archived merchant warnings at one frozen shard snapshot and count whole menus."""
from concurrent.futures import ProcessPoolExecutor
import gzip
import json
from pathlib import Path

from experiments.sa_calibration_round6.reference import read,write,sha
from .. import development,survey
from . import current

HERE=Path(__file__).parent
COHORTS=('discovery-late-10000-v39','discovery-mix-1000-v46','discovery-mix-1000-v54','discovery-300-v56','discovery-mix-10000-v57')

def run():
    manifests={};jobs=[];fixed={r['seed'] for r in read(survey.HERE/'THROUGH_PAYMENT.json')}
    for label in COHORTS:
        root=survey.HERE.parent/'runs'/label
        data={'shards':{},'archived_games':0,'shop_warnings':0}
        for p in sorted(root.glob('shard-*.jsonl.gz')):
            data['shards'][p.name]=sha(p)
            for line in gzip.open(p,'rt'):
                record=json.loads(line);data['archived_games']+=1
                if survey.audit.GAP in record.get('action_gap_counts',{}):
                    jobs.append((record,label,current.__name__));data['shop_warnings']+=1
        manifests[label]=data
    jobs.sort(key=lambda job:(job[1]=='discovery-late-10000-v39',job[0]['seed'] not in fixed))
    print('frozen',[(k,d['archived_games'],d['shop_warnings']) for k,d in manifests.items()],flush=True)
    results=[]
    with ProcessPoolExecutor(3) as pool:
        for n,r in enumerate(pool.map(development.inspect,jobs),1):
            results.append(r)
            if n%20==0:print(n,'/',len(jobs),flush=True)
    def totals(rows):
        return dict(games=len(rows),all_replayed=sum(r['archived_actions']==r['replayed_actions'] for r in rows),
            complete_games=sum(bool(r['shops']) and all(s['complete'] for s in r['shops']) for r in rows),shops=sum(len(r['shops']) for r in rows),
            complete_shops=sum(s['complete'] for r in rows for s in r['shops']))
    groups={k:totals([r for r in results if r['cohort']==k]) for k in COHORTS}
    groups['fixed_131']=totals([r for r in results if r['cohort']==COHORTS[0] and r['seed'] in fixed])
    write(HERE/'COHORT.json',dict(sources=manifests,signature=current.interface_signature().metadata(),groups=groups,games=results))
    print(groups,flush=True)

if __name__=='__main__':run()
