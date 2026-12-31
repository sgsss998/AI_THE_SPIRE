"""The campaign entry for R7 candidates whose wait command has several meanings."""
from argparse import ArgumentParser
from functools import partial
from importlib import import_module
import json
from pathlib import Path

from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_wing_and_split import run as audited

HERE = Path(__file__).resolve().parent
BASELINE = "experiments.sa_calibration_round7.development_pairs.registered_dot81_three_fixes.edition"


def worker(job, name=BASELINE, cap=2000):
    """Use the edition's original-action receipts before issuing a game verdict."""
    suite = audited.suite(name)
    return suite.campaign.worker(job, name, cap)


def sources(runtime):
    database = audited.harness.base.old.previous.shared.files
    records = bind(audited.sources, NAME=runtime.__name__, edition=runtime)()
    for path in (Path(__file__), Path(audited.__file__)):
        records[str(path.relative_to(database.HERE))] = database.sha(path)
    return records


def replay_registered(name, task):
    runtime = import_module(name)
    replay = bind(audited.harness.base.replay, NAME=name, edition=runtime, suite=audited.suite, verify=audited.verify)
    return replay(task)


def cohort(runtime, workers, indices):
    name = runtime.__name__
    report_dir = Path(runtime.__file__).resolve().parent
    run = bind(audited.harness.base.run, NAME=name, HERE=report_dir, edition=runtime,
               sources=partial(sources, runtime), replay=partial(replay_registered, name))
    return run(workers, indices)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("task", choices=("job", "cohort", "audit", "fixed", "heart"))
    parser.add_argument("--edition", default=BASELINE)
    parser.add_argument("--job", type=Path, help="single registered input JSON")
    parser.add_argument("--indices", type=int, nargs="+", default=[])
    parser.add_argument("--workers", type=int, default=3)
    args = parser.parse_args()
    if args.task == "job":
        if args.job is None:
            parser.error("job requires --job")
        _, encoded = worker(json.loads(args.job.read_bytes()), args.edition)
        print(encoded)
        return
    runtime = import_module(args.edition)
    if args.task == "cohort":
        cohort(runtime, args.workers, args.indices)
    elif args.task == "audit":
        audited.harness.cohort_audit.audit(
            runtime, Path(runtime.__file__).resolve().parent, audited.HERE, sources(runtime), audited.verify
        )
    elif args.task == "fixed":
        audited.harness.base.common.fixed(args.edition, args.workers)
    elif args.task == "heart":
        audited.harness.base.common.verify_heart(args.edition)


if __name__ == "__main__":
    main()
