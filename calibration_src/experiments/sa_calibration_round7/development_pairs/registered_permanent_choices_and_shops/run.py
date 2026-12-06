"""Replay signed cases and fixed inputs using the same public interface as training."""
from argparse import ArgumentParser
from pathlib import Path
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_slime_and_purge_effects import run as prior
from . import edition

HERE = Path(__file__).resolve().parent
NAME = edition.__name__
harness = prior.harness


def sources():
    files = harness.base.old.previous.shared.files
    records = bind(prior.sources, NAME=NAME, edition=edition)()
    for source in (__file__, edition.__file__, prior.__file__, prior.edition.__file__):
        path = Path(source).resolve()
        records[str(path.relative_to(files.HERE))] = files.sha(path)
    return records


def replay(task):
    return bind(harness.base.replay, NAME=NAME, edition=edition, suite=prior.suite, verify=prior.verify)(task)


run = bind(harness.base.run, NAME=NAME, HERE=HERE, edition=edition, sources=sources, replay=replay)


if __name__ == '__main__':
    cli = ArgumentParser(description=__doc__)
    cli.add_argument('check', choices=('cohort', 'fixed', 'heart', 'audit'))
    cli.add_argument('--workers', type=int, default=3)
    cli.add_argument('--indices', nargs='+', type=int)
    options = cli.parse_args()
    if options.check == 'cohort':
        run(options.workers, options.indices or ())
    elif options.check == 'fixed':
        harness.base.common.fixed(NAME, options.workers)
    elif options.check == 'heart':
        harness.base.common.verify_heart(NAME)
    else:
        harness.cohort_audit.audit(edition, HERE, prior.prior.HERE, sources(), prior.verify)
