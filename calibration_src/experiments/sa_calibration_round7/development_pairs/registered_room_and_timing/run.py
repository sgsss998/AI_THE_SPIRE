"""Use the original 367 jobs with verifiable contextual waits in the newer public action mask."""
import argparse
import gzip
import hashlib
import json
from functools import lru_cache
from pathlib import Path
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from .. import registered_rules_runner as previous
from ...deep_state.roster_offers import gate
from ..registered_hand_bottle_rules.bark import receipts

NAME=__package__+'.edition'
suite=lru_cache(bind(previous.suite.__wrapped__,build=receipts.build))

def replay(name,task):
    q=suite(name)
    entry=q.replay(task)
    path=task[-1]/'routes'/f'{entry["index"]:04}.json.gz'
    with gzip.open(path,'rt') as stream:
        row=json.load(stream)['row']
    with q.geometry.for_runtime(q.edition):
        shape=q.geometry.describe(q.edition.interface_signature())
        receipts.verify_extra(row,shape,gate.verify_extra)
    return entry

def runner_files(name):
    files=previous.runner_files(name)
    for src in (__file__,receipts.__file__,receipts.souls.__file__):
        path=Path(src)
        files[str(path.relative_to(previous.shared.files.HERE))]=previous.shared.files.sha(path)
    return files

cohort=bind(previous.cohort,suite=suite,runner_files=runner_files,replay=replay)

def sample(indices):
    q=suite(NAME)
    signature=q.edition.interface_signature().state_sha256
    digest=hashlib.sha256(json.dumps(runner_files(NAME),sort_keys=True).encode()).hexdigest()
    folder=q.campaign.HERE/'cohort'/signature/digest
    tasks=previous.batch.registered_tasks(signature,folder)
    if not set(indices)<=set(t[0]['index'] for t in tasks):
        raise ValueError('Unknown historical game')
    for task in tasks:
        if task[0]['index'] in indices:
            record=replay(NAME,task)
            print(record['index'],record['end'],record['decisions'],record['flags'],flush=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('check',choices=('heart','cohort','fixed','sample'))
    parser.add_argument('--workers',type=int,default=3,choices=range(1,17))
    parser.add_argument('--indices',nargs='+',type=int,default=[524,1301,1471])
    args=parser.parse_args()
    if args.check=='cohort':print(cohort(NAME,args.workers))
    elif args.check=='sample':sample(args.indices)
    elif args.check=='heart':previous.verify_heart(NAME)
    else:previous.fixed(NAME,args.workers)
