"""Run the same registered game and whole-menu comparisons on the combined room rules."""
import argparse
from pathlib import Path
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_shop_combat_pickers import run as prior
from . import edition

HERE=Path(__file__).resolve().parent
NAME=edition.__name__

def sources():
    records=bind(prior.sources,NAME=NAME,edition=prior.edition)()
    files=prior.base.old.previous.shared.files
    for entry in (__file__,prior.__file__,edition.__file__,prior.edition.__file__):
        path=Path(entry).resolve()
        records[str(path.relative_to(files.HERE))]=files.sha(path)
    return records

def replay(task):
    return bind(prior.replay,NAME=NAME,edition=edition)(task)

def run(workers,indices):
    return bind(prior.run,NAME=NAME,HERE=HERE,edition=edition,sources=sources,replay=replay)(workers,indices)

if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('check',choices=('cohort','fixed','heart','audit'))
    cli.add_argument('--workers',type=int,default=4)
    cli.add_argument('--indices',nargs='+',type=int)
    args=cli.parse_args()
    if args.check=='cohort':run(args.workers,args.indices or ())
    elif args.check=='fixed':prior.base.common.fixed(NAME,args.workers)
    elif args.check=='heart':prior.base.common.verify_heart(NAME)
    else:prior.cohort_audit.audit(edition,HERE,prior.base.HERE,sources(),prior.verify)
