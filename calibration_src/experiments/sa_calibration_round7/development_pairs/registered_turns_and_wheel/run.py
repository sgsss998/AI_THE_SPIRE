"""Run ordered retail regressions and the historical cohort on the combined interface."""
from argparse import ArgumentParser
from pathlib import Path
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_book_and_event_transforms import run as previous
from ..registered_round23_liquid import compare
from . import edition

HERE=Path(__file__).resolve().parent
NAME=edition.__name__
harness=previous.harness
verify=previous.verify

def sources():
    files=harness.base.old.previous.shared.files
    records=bind(previous.previous.sources, NAME=NAME, edition=edition)()
    for src in (__file__,edition.__file__,previous.__file__,previous.edition.__file__):
        path=Path(src).resolve()
        records[str(path.relative_to(files.HERE))]=files.sha(path)
    return records

def replay(task):
    return bind(harness.base.replay,NAME=NAME,edition=edition,suite=previous.previous.prior.suite,verify=verify)(task)

def cohort(workers,indices):
    return bind(harness.base.run,NAME=NAME,HERE=HERE,edition=edition,sources=sources,replay=replay)(workers,indices)

if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('operation',choices=('cohort','fixed','heart','original','audit'))
    cli.add_argument('--indices',nargs='+',type=int)
    cli.add_argument('--workers',type=int,default=3)
    opts=cli.parse_args()
    if opts.operation=='cohort':cohort(opts.workers,opts.indices or ())
    elif opts.operation=='heart':harness.base.common.verify_heart(NAME)
    elif opts.operation=='fixed':harness.base.common.fixed(NAME,opts.workers)
    elif opts.operation=='audit':harness.cohort_audit.audit(edition,HERE,previous.HERE,sources(),verify)
    else:
        for i in opts.indices:compare.suite(edition,HERE).run(i)
