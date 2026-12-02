"""Replay the signed candidate and independently verify historical plus merchant receipts."""
from argparse import ArgumentParser
from pathlib import Path
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_shop_combat_pickers import run as harness
from ..registered_rooms_and_boss_gifts import run as previous
from ..registered_shop_acquisitions import gift_receipts
from . import edition

HERE=Path(__file__).resolve().parent
NAME=edition.__name__

def sources():
    stored=bind(previous.sources,NAME=NAME,edition=edition)()
    files=harness.base.old.previous.shared.files
    for entry in (__file__,edition.__file__,gift_receipts.__file__,previous.__file__):
        p=Path(entry).resolve();stored[str(p.relative_to(files.HERE))]=files.sha(p)
    return stored

def verify(row,shape,runtime,job):
    return harness.verify(row,shape,runtime,job)+gift_receipts.verify(row,runtime,job)

def replay(task):
    return bind(harness.base.replay,NAME=NAME,edition=edition,suite=harness.suite,verify=verify)(task)

def run(workers,indices):
    return bind(harness.base.run,NAME=NAME,HERE=HERE,edition=edition,sources=sources,replay=replay)(workers,indices)

if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('check',choices=('cohort','fixed','heart','audit'))
    cli.add_argument('--workers',type=int,default=4)
    cli.add_argument('--indices',nargs='+',type=int)
    opt=cli.parse_args()
    if opt.check=='cohort':run(opt.workers,opt.indices or ())
    elif opt.check=='fixed':harness.base.common.fixed(NAME,opt.workers)
    elif opt.check=='heart':harness.base.common.verify_heart(NAME)
    else:harness.cohort_audit.audit(edition,HERE,previous.HERE,sources(),verify)
