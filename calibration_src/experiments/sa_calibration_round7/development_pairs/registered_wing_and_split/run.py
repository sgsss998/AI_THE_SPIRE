"""Run the signed 367, the fixed strategies, the Heart route and original-game checks on one edition."""
from argparse import ArgumentParser
from functools import lru_cache
from pathlib import Path
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_turns_and_wheel import run as previous
from ..registered_slime_and_purge_effects import run as audited
from ..registered_round25_fungus import receipts
from ..registered_combat_timing_and_retain import paired
from ..registered_golden_wing_leave import controls
from . import edition

HERE=Path(__file__).resolve().parent
NAME=edition.__name__
harness=audited.harness
suite=lru_cache(bind(harness.base.common.suite.__wrapped__,build=receipts.build))
historical=bind(harness.verify,check_inputs=bind(harness.base.leader.verify_row,receipts=receipts))
verify=bind(audited.verify,historical=historical)

def sources():
    files=harness.base.old.previous.shared.files
    record=bind(previous.sources,NAME=NAME,edition=edition)()
    for p in map(Path,(__file__,edition.__file__,previous.__file__,audited.__file__,receipts.__file__,receipts.previous.__file__)):
        record[str(p.relative_to(files.HERE))]=files.sha(p)
    return record

def replay(task):
    return bind(harness.base.replay,NAME=NAME,edition=edition,suite=suite,verify=verify)(task)

def cohort(workers,indices):
    return bind(harness.base.run,NAME=NAME,HERE=HERE,edition=edition,sources=sources,replay=replay)(workers,indices)

def original(n):
    paired.compare.suite(edition,HERE,(paired.wheel,paired.forethought,paired.bottle,paired.elapsed,
                                       paired.powers.wrap,controls.wrap)).run(n)

if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('task',choices=('cohort','fixed','heart','original','audit'))
    cli.add_argument('--indices',nargs='+',type=int);cli.add_argument('--workers',type=int,default=3)
    args=cli.parse_args()
    if args.task=='cohort':cohort(args.workers,args.indices or ())
    elif args.task=='fixed':harness.base.common.fixed(NAME,args.workers)
    elif args.task=='heart':harness.base.common.verify_heart(NAME)
    elif args.task=='audit':harness.cohort_audit.audit(edition,HERE,previous.previous.HERE,sources(),verify)
    else:
        for n in args.indices:original(n)
