"""Replay only previously flagged development games, preserving each registered game and process seed."""
from argparse import ArgumentParser
from concurrent.futures import ProcessPoolExecutor
import gzip
import json
from pathlib import Path

from .. import campaign as files
from ..late_shops.courier.training import campaign as runner
from .rescore import score


def replay(item):
    job, edition, cap = item
    _, encoded = runner.worker(job, edition, cap)
    return score(json.loads(encoded))


def run(base, shard_count, edition, dest, workers):
    source = files.RUNS / base
    data = files.read(source / 'manifest.json')
    if data['purpose'] == 'acceptance':
        raise ValueError('Calibration replay needs a development batch')
    # The older batch predates the independent process field. Give each of its
    # jobs one fixed process state so future candidates can replay it verbatim.
    master = 'r7-process-calibration|' + files.sha(source / 'manifest.json')
    jobs = {job['seed']: job if 'process_rng' in job else runner.process_jobs([job], master)[0]
            for job in data['jobs']}
    selected = []
    hashes = {}
    for index in range(shard_count):
        shard = source / f'shard-{index:04d}.jsonl.gz'
        hashes[shard.name] = files.sha(shard)
        with gzip.open(shard, 'rt') as lines:
            for line in lines:
                old = score(json.loads(line))
                job = jobs[old['seed']]
                if job['strategy'] != old['strategy']:
                    raise ValueError('Development policy changed')
                if old['flagged'] or old['reason'] not in files.TERMINAL:
                    selected.append((job, old))
    dest.mkdir(parents=True, exist_ok=True)
    manifest = dict(source=base, source_manifest=files.sha(source / 'manifest.json'), shards=hashes,
                    edition=edition, runtime=runner.environment(edition), cap=data['cap'],
                    process_assignment='preserved' if 'process_rng' in data['jobs'][0] else master,
                    jobs=[job for job, _ in selected])
    manifest_path = dest / 'manifest.json'
    if manifest_path.exists() and manifest != files.read(manifest_path):
        raise ValueError('Different version or source for the existing replay')
    files.write(manifest_path, manifest)
    pending = []
    records = []
    for job, old in selected:
        path = dest / f"{job['index']}.json"
        if path.exists():
            record = files.read(path)
            if record['before'] != old or record['job'] != job or record['after']['seed'] != job['seed']:
                raise ValueError('Cached case does not match its source')
            records.append(record)
        else:
            pending.append((job, old))
    with ProcessPoolExecutor(workers) as pool:
        results = pool.map(replay, ((job, edition, data['cap']) for job, _ in pending))
        for (job, old), new in zip(pending, results, strict=True):
            record = dict(job=job, before=old, after=new)
            files.write(dest / f"{job['index']}.json", record)
            records.append(record)
    records.sort(key=lambda row: row['job']['index'])
    clean = [r for r in records if r['after']['reason'] in files.TERMINAL and not r['after']['flagged']]
    result = dict(manifest_sha256=files.sha(manifest_path), cases=len(records), clean=len(clean),
                  repeats=sum(r['after']['repeat'] for r in records),
                  remaining=[r['after'] for r in records if r not in clean])
    files.write(dest / 'RESULT.json', result)
    print(base, len(records), len(clean), flush=True)


if __name__ == '__main__':
    parser = ArgumentParser()
    parser.add_argument('base')
    parser.add_argument('shards', type=int)
    parser.add_argument('edition')
    parser.add_argument('dest', type=Path)
    parser.add_argument('--workers', type=int, default=1)
    args = parser.parse_args()
    run(args.base, args.shards, args.edition, args.dest, args.workers)
