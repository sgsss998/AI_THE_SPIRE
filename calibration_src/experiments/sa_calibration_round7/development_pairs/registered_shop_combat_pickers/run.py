"""Replay the registered routes with every public wait and both forms of shop purchase audited."""
from argparse import ArgumentParser
from functools import lru_cache
from pathlib import Path
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_reward_and_selection import run as base, cohort_audit
from ..registered_shop_frontiers import receipts as colorless
from ..registered_shop_acquisitions import receipts as regular
from ..registered_permanent_picker_belt import receipts as timing
from . import edition

HERE=Path(__file__).resolve().parent
NAME=edition.__name__
suite=lru_cache(bind(base.common.suite.__wrapped__,build=timing.build))
check_inputs=bind(base.leader.verify_row,receipts=timing)

def sources():
    records=bind(base.sources,NAME=NAME)()
    files=base.old.previous.shared.files
    for entry in (__file__,timing.__file__,colorless.__file__,regular.__file__,edition.composition.__file__,
                  edition.core.__file__,edition.victory.__file__,edition.shop.__file__,base.__file__):
        path=Path(entry).resolve()
        records[str(path.relative_to(files.HERE))]=files.sha(path)
    return records

def verify(row,shape,runtime,job):
    targets=check_inputs(row,shape,runtime,job)
    cards=[dict(kind='colorless_shop_purchase',**sale) for sale in colorless.verify(row,runtime,job)]
    return targets+cards+regular.verify(row,runtime,job)

def replay(task):
    return bind(base.replay,NAME=NAME,edition=edition,suite=suite,verify=verify)(task)

def run(workers,indices):
    return bind(base.run,edition=edition,NAME=NAME,HERE=HERE,sources=sources,replay=replay)(workers,indices)

if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('check',choices=('cohort','fixed','heart','audit'))
    parser.add_argument('--workers',type=int,default=4)
    parser.add_argument('--indices',type=int,nargs='+')
    args=parser.parse_args()
    if args.check=='cohort':run(args.workers,args.indices or ())
    elif args.check=='fixed':base.common.fixed(NAME,args.workers)
    elif args.check=='heart':base.common.verify_heart(NAME)
    else:cohort_audit.audit(edition,HERE,base.HERE,sources(),verify)
