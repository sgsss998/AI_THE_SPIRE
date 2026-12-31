"""Replay the original problem cohort with the selectable runtime pinned to this edition."""
import argparse
import gzip
import hashlib
import json
import os
import tempfile
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from ..development_census import census
from ..registered_discovery_repairs.exceptions import classify
from . import campaign, edition


def write_atomic(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as temp:
        name = temp.name
        try:
            temp.write(data)
            temp.flush()
            os.fsync(temp.fileno())
        except BaseException:
            Path(name).unlink(missing_ok=True)
            raise
    try:
        os.replace(name, path)
    finally:
        Path(name).unlink(missing_ok=True)


def registered_tasks(signature, folder):
    manifest = census.FOLDER / 'manifest.json'
    if campaign.files.sha(manifest) != census.MANIFEST:
        raise ValueError('Development manifest changed')
    jobs = campaign.files.read(manifest)['jobs']
    book = campaign.files.read(census.HERE / 'CENSUS_10000.json')
    indices = set(book['indices'])
    if len(indices) != 367 or len(book['indices']) != 367 or book['source_manifest'] != census.MANIFEST:
        raise ValueError('Invalid original cohort')
    tasks = []
    for name, digest in sorted(book['shards'].items()):
        archive = census.FOLDER / name
        if campaign.files.sha(archive) != digest:
            raise ValueError(f'Changed original shard: {name}')
        offset = int(archive.name.split('-')[1].split('.')[0]) * 100
        with gzip.open(archive, 'rt') as stream:
            for index, line in enumerate(stream, offset):
                if index not in indices:
                    continue
                row, job = json.loads(line), jobs[index]
                if (index != job['index'] or row['seed'] != job['seed'] or
                        row['strategy'] != job['strategy'] or
                        row['process_rng']['process_initial_words'] != job['process_rng']['initial_words'] or
                        not classify(row)):
                    raise ValueError(f'Wrong original game at index {index}')
                tasks.append((job, row['trace_sha256'], row['actions'], signature, folder))
    if {task[0]['index'] for task in tasks} != indices or len(tasks) != len(indices):
        raise ValueError('Source coverage mismatch')
    return tasks


def replay(task):
    job, old_trace, old_actions, signature, folder = task
    index = job['index']
    path = folder / 'routes' / f'{index:04}.json.gz'
    identity = dict(job=job, original_trace=old_trace, manifest=census.MANIFEST, signature=signature)
    if path.exists():
        with gzip.open(path, 'rt') as stream:
            saved = json.load(stream)
        if saved['identity'] != identity:
            raise ValueError(f'Changed checkpoint identity for {index}')
        row = saved['row']
    else:
        if edition.interface_signature().state_sha256 != signature:
            raise ValueError('Worker edition changed')
        actual, encoded = campaign.worker(job, campaign.DEFAULT, 2000)
        if actual != index:
            raise ValueError('Unexpected worker index')
        row = json.loads(encoded)
    if (row['seed'] != job['seed'] or row['strategy'] != job['strategy'] or
            row['process_rng']['process_initial_words'] != job['process_rng']['initial_words'] or
            not row['determinism']['checked'] or
            row['audited_process_sha256'] != campaign.receipt(row, job)):
        raise ValueError(f'Invalid replay receipt for {index}')
    if not path.exists():
        payload = json.dumps(dict(identity=identity, row=row), separators=(',', ':')).encode()
        write_atomic(path, gzip.compress(payload, mtime=0))
    actions = row['actions']
    first_change = next((i for i, (old, new) in enumerate(zip(old_actions, actions)) if old != new),
                        min(len(old_actions), len(actions)))
    candidates = [(row[k]['step'], k) for k in ('first_partial', 'first_semantic') if row[k]]
    if row['reason'] not in ('loss', 'win'):
        candidates.append((len(actions), 'stop'))
    return dict(index=index, seed=row['seed'], strategy=row['strategy'], flags=classify(row),
                end=row['reason'], floor=row['engine_floor'], cause=row['cause'], decisions=len(actions),
                old_prefix=first_change, old_decisions=len(old_actions), first=min(candidates, default=None),
                trace=row['trace_sha256'], receipt=row['audited_process_sha256'], record=campaign.files.sha(path))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workers', type=int, default=2)
    parser.add_argument('--shard', type=int, default=0)
    parser.add_argument('--shards', type=int, default=1)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.workers < 1 or not 0 <= args.shard < args.shards:
        parser.error('Invalid shard or worker count')
    signature = edition.interface_signature().state_sha256
    provenance = hashlib.sha256()
    for path in (Path(__file__), Path(campaign.__file__), Path(classify.__code__.co_filename)):
        provenance.update(path.read_bytes())
    runner = provenance.hexdigest()
    folder = args.output / signature / runner
    tasks = [t for t in registered_tasks(signature, folder) if t[0]['index'] % args.shards == args.shard]
    rows = []
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        for row in pool.map(replay, tasks, chunksize=1):
            rows.append(row)
            if len(rows) % 25 == 0:
                print(f'{len(rows)}/{len(tasks)}', flush=True)
    counts = Counter('+'.join(row['flags']) or 'clean' for row in rows)
    result = dict(signature=signature, runner=runner, source_manifest=census.MANIFEST,
                  entry=campaign.DEFAULT, shard=args.shard, shards=args.shards, count=len(rows),
                  counts=dict(counts), rows=rows)
    report = folder / f'RESULT_{args.shard}_of_{args.shards}.json'
    write_atomic(report, (json.dumps(result, indent=2) + '\n').encode())
    print(report, counts, flush=True)


if __name__ == '__main__':
    main()
