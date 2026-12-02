"""Verify the release using the existing audited runner, fixed inputs and heart trajectory."""
from argparse import ArgumentParser
from pathlib import Path
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_permanent_choices_and_shops import run as previous
from ..registered_courier_and_combat_rewards import run as last_full
from . import edition

HERE = Path(__file__).resolve().parent
NAME = edition.__name__
harness = previous.harness

def sources():
    files = harness.base.old.previous.shared.files
    records = bind(previous.sources, NAME=NAME, edition=edition)()
    for source in (__file__, edition.__file__, previous.__file__, previous.edition.__file__):
        path = Path(source).resolve()
        records[str(path.relative_to(files.HERE))] = files.sha(path)
    return records

verify = previous.prior.verify
def replay(task):
    return bind(harness.base.replay, NAME=NAME, edition=edition, suite=previous.prior.suite, verify=verify)(task)

def cohort(workers,indices):
    return bind(harness.base.run, NAME=NAME, HERE=HERE, edition=edition, sources=sources, replay=replay)(workers, indices)

if __name__=='__main__':
    args=ArgumentParser(description=__doc__)
    args.add_argument('check', choices=('cohort','fixed','heart','audit'))
    args.add_argument('--workers', type=int, default=3)
    args.add_argument('--indices', nargs='+', type=int)
    opt=args.parse_args()
    if opt.check=='cohort':cohort(opt.workers,opt.indices or ())
    elif opt.check=='heart':harness.base.common.verify_heart(NAME)
    elif opt.check=='fixed':harness.base.common.fixed(NAME,opt.workers)
    else:harness.cohort_audit.audit(edition,HERE,last_full.HERE,sources(),verify)
