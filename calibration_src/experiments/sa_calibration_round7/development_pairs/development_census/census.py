"""Enumerate first omissions, rule disagreements and hard stops across whole registered shards."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
import gzip,json
from pathlib import Path
from ... import campaign

HERE=Path(__file__).resolve().parent
FOLDER=campaign.RUNS/'development-joint-rewards-10000'
MANIFEST='398fdd7b2619bd56eb14e3fb6cb3fb82a1ad54d957ac9a8681ae2c266e272b03'

def run(count):
    if count<100 or count>10000 or count%100:raise ValueError('Expected an entire number of registered 100-game shards')
    path=FOLDER/'manifest.json'
    assert campaign.sha(path)==MANIFEST
    m=campaign.read(path);jobs=m['jobs'];assert len(jobs)==10000
    outcomes=Counter();firsts=defaultdict(list);stops=defaultdict(list);semantics=defaultdict(list);bad=[];pins={}
    all_interventions=[];policy=Counter();max_floor=0;actions=0;old=campaign.read(HERE.parent/'registered_encounters/COHORT.json')
    known={r['job']['index'] for r in old['cases']};covered=set()
    for part in range(count//100):
        archive=FOLDER/f'shard-{part:04d}.jsonl.gz'
        pins[archive.name]=campaign.sha(archive)
        with gzip.open(archive,'rt') as stream:rows=list(map(json.loads,stream))
        assert len(rows)==100
        for j,row in enumerate(rows):
            i=part*100+j;job=jobs[i]
            assert job['index']==i and (row['seed'],row['strategy'])==(job['seed'],job['strategy'])
            rng=row['process_rng'];assert rng['process_initial_words']==job['process_rng']['initial_words']
            end=row['reason'];outcomes[end]+=1;policy[row['strategy']]+=1;max_floor=max(max_floor,row['engine_floor'])
            actions+=len(row['actions'])
            witness=dict(index=i,seed=job['seed'],trace=row['trace_sha256'],process=row['audited_process_sha256'])
            if not row['determinism']['matched']:bad.append(witness)
            partial=row['first_partial'];semantic=row['first_semantic']
            if partial:
                after=partial['after'];key=(after['page'],tuple(sorted(after['gaps'])))
                firsts[key].append(dict(witness,step=partial['step'],floor=after['floor'],scene=after['scene']))
            if semantic:
                key=(semantic['before']['page'],tuple(sorted({f['kind'] for f in semantic['findings']})))
                semantics[key].append(dict(witness,step=semantic['step'],floor=semantic['before']['floor']))
            if end not in ('loss','win'):
                key=(end,row['page'],tuple(sorted(row['cause'] or [])))
                stops[key].append(dict(witness,step=len(row['actions']),floor=row['engine_floor']))
            if end not in ('loss','win') or partial or semantic or not row['determinism']['matched']:
                all_interventions.append(i)
                if i in known:covered.add(i)
    def group(table):
        return [dict(label=list(key),count=len(values),example=values[0],indices=[v['index'] for v in values])
                for key,values in sorted(table.items(),key=lambda kv:(-len(kv[1]),kv[0]))]
    result=dict(development_only=True,environment=m['environment']['entry'],signature=m['environment']['interface']['state_sha256'],
        source_manifest=MANIFEST,scope=count,shards=pins,outcomes=dict(outcomes),strategy_counts=dict(policy),decisions=actions,
        max_floor=max_floor,unique_flagged=len(all_interventions),unflagged=count-len(all_interventions),
        unseen_in_historical_170=len(set(all_interventions)-known),in_historical_170=len(covered),indices=all_interventions,
        first_incomplete=group(firsts),first_semantic=group(semantics),hard_stops=group(stops),determinism_mismatches=bad)
    if count==10000:
        finished=campaign.read(FOLDER/'RESULT.json')
        assert finished['completed']==count and finished['shards']==pins and finished['outcomes']==outcomes
        result['complete_source_result']=campaign.sha(FOLDER/'RESULT.json')
    campaign.write(HERE/f'CENSUS_{count}.json',result)
    print(count,dict(outcomes),len(all_interventions),result['unseen_in_historical_170'],[(v['label'],v['count']) for v in result['first_incomplete'][:4]],flush=True)

if __name__=='__main__':
    parser=ArgumentParser();parser.add_argument('count',type=int);run(parser.parse_args().count)
