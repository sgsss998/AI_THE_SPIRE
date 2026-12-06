"""Recheck the identical 367 recorded games when only the merchant receipt reader changes."""
from hashlib import sha256
import gzip
import json
import os

from ..registered_unified_candidate import batch
from . import run

OLD_READER = '1f2ad0927d4ee80e1257aa1933fef2e079d8d3dc9b9d0ff755aa6fda711a7978'
OLD_RUNNER = '5cb2a53d0731e176f2a886985f08a9169985ac2d8d4f292bf25a14fece19ddc1'

def signature(mapping):
    return sha256(json.dumps(mapping, sort_keys=True).encode()).hexdigest()

def recheck():
    runtime = run.edition.interface_signature().state_sha256
    sources = run.sources()
    key, = [k for k in sources if k.endswith('/registered_shop_acquisitions/gift_receipts.py')]
    previous = {**sources, key: OLD_READER}
    assert signature(previous) == OLD_RUNNER and sources[key] != OLD_READER
    root = run.HERE / 'cohort' / runtime
    before, after = root / OLD_RUNNER, root / signature(sources)
    tasks = batch.registered_tasks(runtime, before)
    files = {f"{job['index']:04}.json.gz" for job, *_ in tasks}
    assert files == {p.name for p in (before / 'routes').glob('*.json.gz')}
    (after / 'routes').mkdir(parents=True, exist_ok=True)
    receipts = {}
    for job, trace, _, _, _ in tasks:
        name = f"{job['index']:04}.json.gz"
        src, dst = before / 'routes' / name, after / 'routes' / name
        with gzip.open(src, 'rt') as stream:
            record = json.load(stream)
        assert record['identity'] == dict(job=job, original_trace=trace, manifest=batch.census.MANIFEST, signature=runtime)
        row = record['row']
        assert row['seed'] == job['seed'] and row['strategy'] == job['strategy']
        assert row['determinism']['checked'] and row['determinism']['matched']
        assert row['trace_sha256'] == row['determinism']['repeat_trace_sha256']
        assert row['audited_process_sha256'] == batch.campaign.receipt(row, job)
        if not dst.exists():
            os.link(src, dst)
        receipts[name] = batch.campaign.files.sha(src)
        assert batch.campaign.files.sha(dst) == receipts[name]
    result = dict(interface=runtime, old_runner=OLD_RUNNER, corrected_runner=signature(sources),
                  changed_reader=key, old_reader=OLD_READER, new_reader=sources[key], count=len(receipts),
                  original_routes=receipts)
    batch.write_atomic(run.HERE / 'VERIFIER_REPLAY.json', (json.dumps(result, indent=2)+'\n').encode())
    print('Verified and retained', len(receipts), 'original trajectories for the corrected receipt reader.', flush=True)

if __name__ == '__main__':
    recheck()
