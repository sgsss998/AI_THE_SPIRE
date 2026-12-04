"""Run the original 367 jobs with signed receipts for both contextual waits and seventh targets."""
from concurrent.futures import ProcessPoolExecutor, as_completed
from functools import lru_cache, partial
from pathlib import Path
from types import SimpleNamespace
import argparse
import gzip
import hashlib
import json
from collections import Counter
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from .. import registered_rules_runner as common
from ..registered_room_and_timing import run as old
from ..registered_target_receipts import findings,leader
from ..registered_selection_controls import timing
from ..registered_unified_candidate import batch
from . import edition

NAME=edition.__name__
HERE=Path(__file__).resolve().parent
suite=lru_cache(bind(common.suite.__wrapped__,build=timing.build))
verify=bind(leader.verify_row,receipts=timing)


def sources():
    recorded=old.runner_files(NAME)
    files=old.previous.shared.files
    for name in (__file__,leader.__file__,findings.__file__,timing.__file__):
        p=Path(name).resolve();recorded[str(p.relative_to(files.HERE))]=files.sha(p)
    return recorded


def replay(task):
    q=suite(NAME)
    runtime=SimpleNamespace(**dict(vars(q.campaign),worker=partial(findings.worker,q)))
    entry=bind(q.replay,campaign=runtime)(task)
    with gzip.open(task[-1]/'routes'/f'{entry["index"]:04}.json.gz','rt') as file:
        data=json.load(file)
    with edition.geometry.for_runtime(edition):
        extra=verify(data['row'],edition.geometry.describe(edition.interface_signature()),edition,task[0])
    return entry,extra


def run(workers,indices=()):
    sig=edition.interface_signature().state_sha256
    files=sources();digest=hashlib.sha256(json.dumps(files,sort_keys=True).encode()).hexdigest()
    folder=HERE/'cohort'/sig/digest;tasks=batch.registered_tasks(sig,folder)
    if indices:
        assert set(indices)<=set(t[0]['index'] for t in tasks)
        tasks=[t for t in tasks if t[0]['index'] in indices]
    errors={};results=[]
    with ProcessPoolExecutor(workers) as pool:
        jobs={pool.submit(replay,t):t[0]['index'] for t in tasks}
        for future in as_completed(jobs):
            index=jobs[future]
            try:
                row,proof=future.result();results.append((row,proof))
                if indices:print(index,row['end'],row['flags'],row['decisions'],flush=True)
            except Exception as exc:
                errors[index]=repr(exc);print('unverified',index,repr(exc),flush=True)
    if errors:raise RuntimeError(errors)
    results.sort(key=lambda pair:pair[0]['index']);rows=[r for r,x in results]
    counts=Counter('+'.join(r['flags']) or 'clean' for r in rows)
    if not indices:
        assert len(rows)==len({r['index'] for r in rows})==367
        data=dict(signature=sig,runner=digest,runner_sources=files,source_manifest=batch.census.MANIFEST,entry=NAME,
                  shard=0,shards=1,count=len(rows),counts=dict(counts),rows=rows,target_evidence={str(r['index']):x for r,x in results if x})
        batch.write_atomic(folder/'RESULT_0_of_1.json',(json.dumps(data,indent=2)+'\n').encode())
    print(sig,dict(counts),flush=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('check',choices=('cohort','fixed','heart'))
    parser.add_argument('--workers',type=int,default=4,choices=range(1,17));parser.add_argument('--indices',nargs='+',type=int)
    args=parser.parse_args()
    if args.check=='cohort':run(args.workers,args.indices or ())
    elif args.check=='fixed':common.fixed(NAME,args.workers)
    else:common.verify_heart(NAME)
