"""Run fixed problem seeds immediately on a successor and keep each old and new determination."""
from argparse import ArgumentParser
from concurrent.futures import ProcessPoolExecutor
from importlib import import_module
from pathlib import Path
import gzip,json
from .. import campaign as files
from . import campaign as runner

def score(row):
    return dict(seed=row['seed'],strategy=row['strategy'],reason=row['reason'],floor=row['engine_floor'],
        page=row['page'],actions=len(row['actions']),first_partial=row['first_partial'],first_semantic=row['first_semantic'],
        flagged=bool(row['first_issue'] or row['incomplete_action_sets'] or row['action_gap_counts'] or
                     row['semantic_counts'] or not row['determinism']['matched']),trace=row['trace_sha256'],
        repeat=row['determinism']['matched'],cause=row['cause'])

def work(item):
    job,edition,cap=item
    _,encoded=runner.worker(job,edition,cap)
    return score(json.loads(encoded))

def run(base,shards,edition,dest,workers):
    folder=files.RUNS/base
    source=files.read(folder/'manifest.json')
    target=import_module(edition).interface_signature().metadata()
    jobs=[];shas={}
    for i in range(shards):
        path=folder/f'shard-{i:04d}.jsonl.gz'
        shas[path.name]=files.sha(path)
        with gzip.open(path,'rt') as records:
            for n,line in enumerate(records,i*100):
                row=json.loads(line);job=source['jobs'][n]
                assert (job['seed'],job['strategy'])==(row['seed'],row['strategy'])
                old=score(row)
                if old['flagged'] or old['reason'] not in files.TERMINAL:
                    jobs.append((job,old))
    dest.mkdir(parents=True,exist_ok=True)
    manifest=dict(base=base,source_manifest=files.sha(folder/'manifest.json'),shards=shas,edition=edition,
        successor=target,runner=runner.environment(edition),jobs=[j for j,o in jobs],cap=source['cap'])
    if (dest/'manifest.json').exists() and files.read(dest/'manifest.json')!=manifest:raise ValueError('Source changed')
    files.write(dest/'manifest.json',manifest)
    pending=[];cases=[]
    for job,old in jobs:
        f=dest/(str(job['index'])+'.json')
        if f.exists():
            row=files.read(f)
            if row['before']!=old or row['after']['seed']!=job['seed']:raise ValueError('Incorrect cached result')
            cases.append(row)
        else:pending.append((job,old))
    with ProcessPoolExecutor(workers) as pool:
        for (job,old),after in zip(pending,pool.map(work,((j,edition,source['cap']) for j,o in pending)),strict=True):
            row=dict(index=job['index'],before=old,after=after)
            files.write(dest/(str(job['index'])+'.json'),row);cases.append(row)
    cases.sort(key=lambda r:r['index'])
    good=[r for r in cases if not r['after']['flagged'] and r['after']['reason'] in files.TERMINAL]
    files.write(dest/'RESULT.json',dict(source_manifest=manifest['source_manifest'],manifest=files.sha(dest/'manifest.json'),
        cases=len(cases),clean=len(good),remaining=[dict(index=r['index'],seed=r['after']['seed'],reason=r['after']['reason'],
        page=r['after']['page'],first_partial=(r['after']['first_partial'] or {}).get('step'),
        first_semantic=(r['after']['first_semantic'] or {}).get('step')) for r in cases if r not in good]))
    print(len(cases),len(good),flush=True)

if __name__=='__main__':
    p=ArgumentParser();p.add_argument('base');p.add_argument('shards',type=int);p.add_argument('edition')
    p.add_argument('dest',type=Path);p.add_argument('--workers',type=int,default=2);args=p.parse_args()
    run(args.base,args.shards,args.edition,args.dest,args.workers)
