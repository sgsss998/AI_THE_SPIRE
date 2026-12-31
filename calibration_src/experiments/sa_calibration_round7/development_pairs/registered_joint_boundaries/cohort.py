"""Replay the original problem registration using resumable, per-edition evidence files."""
import argparse
import hashlib
import json
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..calibrated_worker import build
from ..registered_unified_candidate import batch
from . import campaign, edition, geometry, policy_geometry

_worker = build(policy_geometry)

def worker(job, name, cap):
    if name != campaign.DEFAULT:
        raise ValueError(f'Unregistered edition: {name}')
    return _worker(job,name,cap)

_replay = bind(batch.replay, campaign=SimpleNamespace(worker=worker, DEFAULT=campaign.DEFAULT,
               receipt=campaign.receipt, files=campaign.files), edition=edition)

def replay(task):
    return _replay(task)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workers', type=int, default=2)
    parser.add_argument('--output', type=Path, default=campaign.HERE / 'cohort')
    options = parser.parse_args()
    if options.workers < 1:
        parser.error('Expected a positive worker count')
    version = edition.interface_signature().state_sha256
    runner = hashlib.sha256()
    for name in (__file__, batch.__file__, batch.classify.__code__.co_filename, campaign.__file__,
                 edition.__file__, geometry.__file__, policy_geometry.__file__, campaign.HERE.parent/'calibrated_worker.py'):
        runner.update(Path(name).read_bytes())
    folder = options.output / version / runner.hexdigest()
    tasks = batch.registered_tasks(version, folder)
    with ProcessPoolExecutor(options.workers) as workers:
        rows = list(workers.map(replay, tasks, chunksize=1))
    counts = Counter('+'.join(row['flags']) or 'clean' for row in rows)
    result = dict(signature=version, runner=runner.hexdigest(), source_manifest=batch.census.MANIFEST,
                  entry=campaign.DEFAULT, shard=0, shards=1, count=len(rows), counts=dict(counts), rows=rows)
    output = folder / 'RESULT_0_of_1.json'
    batch.write_atomic(output, (json.dumps(result,indent=2)+'\n').encode())
    print(output, counts, flush=True)

if __name__ == '__main__':
    main()
