from argparse import ArgumentParser
from functools import lru_cache
from pathlib import Path
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_courier_and_combat_rewards import run as prior
from . import edition,receipts

HERE=Path(__file__).resolve().parent
NAME=edition.__name__
harness=prior.harness
suite=lru_cache(bind(harness.base.common.suite.__wrapped__,build=receipts.build))
historical=bind(harness.verify,check_inputs=bind(harness.base.leader.verify_row,receipts=receipts))
def sources():
    records=bind(prior.sources,NAME=NAME,edition=edition)()
    files=harness.base.old.previous.shared.files
    for p in map(Path,(__file__,edition.__file__,prior.__file__,prior.edition.__file__,receipts.__file__)):
        records[str(p.relative_to(files.HERE))]=files.sha(p)
    return records
def verify(row,shape,runtime,job):
    return historical(row,shape,runtime,job)+prior.prior.gift_receipts.verify(row,runtime,job)+prior.receipts.verify(row,runtime,job)
def replay(task):
    return bind(harness.base.replay,NAME=NAME,edition=edition,suite=suite,verify=verify)(task)
def run(workers,indices):
    return bind(harness.base.run,NAME=NAME,edition=edition,HERE=HERE,sources=sources,replay=replay)(workers,indices)
if __name__=='__main__':
    cli=ArgumentParser()
    cli.add_argument('check',choices=('cohort','fixed','heart','audit'))
    cli.add_argument('--workers',type=int,default=3)
    cli.add_argument('--indices',nargs='+',type=int)
    opt=cli.parse_args()
    if opt.check=='cohort':run(opt.workers,opt.indices or ())
    elif opt.check=='fixed':harness.base.common.fixed(NAME,opt.workers)
    elif opt.check=='heart':harness.base.common.verify_heart(NAME)
    else:harness.cohort_audit.audit(edition,HERE,prior.HERE,sources(),verify)
