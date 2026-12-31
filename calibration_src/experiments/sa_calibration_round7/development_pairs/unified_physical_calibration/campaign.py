"""Replay the immutable development cohorts with the signed physical edition."""
from pathlib import Path
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..chest_forge_mushroom import campaign as previous
from . import cohorts
from .worker import worker

DEFAULT = __package__ + '.edition'
HERE = Path(__file__).resolve().parent
files = campaign = previous.files
receipt, geometry, process = previous.receipt, previous.geometry, previous.process
run_job = previous.run_job
RUNNER = ('core_entry.py','process_entry.py','map_entry.py','panache_entry.py','edition.py','worker.py',
          'cohorts.py','campaign.py','fixed.py','check_registration.py','smoke.py','DEPENDENCIES.json')

def environment(name):
    if name != DEFAULT:
        raise ValueError('The requested edition does not match this runner')
    report = bind(previous.environment, DEFAULT=DEFAULT)(name)
    hashes = report['runner_sources']
    lock = files.read(HERE/'DEPENDENCIES.json')
    def record(path, expected=None):
        path = path.resolve()
        key = str(path.relative_to(files.HERE.resolve()))
        digest = files.sha(path)
        if expected is not None and digest != expected:
            raise ValueError('Changed frozen physical calibration input: '+key)
        hashes[key] = digest
    for fn in RUNNER:
        record(HERE/fn)
    for rel, expected in lock['direct'].items():
        record(HERE.parent/rel, expected)
    for rel, expected in lock['receipts'].items():
        path = HERE.parent/rel
        record(path, expected)
        base = files.HERE.parents[1] if path.name.startswith('PUBLISH_') else path.parent
        for filename, digest in files.read(path)['files'].items():
            record(base/filename, digest)
    report['policy_revision'] += ', signed integrated shop, physical grids, death, reward, and late-boss rules'
    return report

main = bind(previous.main, DEFAULT=DEFAULT, HERE=HERE, cohorts=cohorts, environment=environment, worker=worker)
if __name__ == '__main__':
    main()
