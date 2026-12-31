"""Replay archived game 2069, compare its complete prefix, and preserve its first gap."""
import gzip
import json
from ..registered_three_shapes import source
from . import campaign, edition

def run():
    job, _ = source.inputs()
    archive = source.HERE / 'ROUTE.json.gz'
    baseline = campaign.files.read(source.HERE / 'NATURAL.json')
    if campaign.files.sha(archive) != baseline['archive']:
        raise ValueError('Three-shapes baseline archive changed')
    old = json.loads(gzip.decompress(archive.read_bytes()))
    index, packed = campaign.worker(job, campaign.DEFAULT, 2000)
    row = json.loads(packed)
    previous, current = old['actions'], row['actions']
    overlap = next((i for i, (left, right) in enumerate(zip(previous, current))
                    if left != right), min(len(previous), len(current)))
    record = campaign.HERE / 'ROUTE_2069.json.gz'
    record.write_bytes(gzip.compress(packed.encode(), mtime=0))
    result = dict(signature=edition.interface_signature().state_sha256, index=index,
                  seed=job['seed'], matching_prefix=overlap, original_actions=len(previous),
                  floor=row['engine_floor'], decisions=len(current), reason=row['reason'],
                  cause=row['cause'], semantic=row['semantic_counts'], first_partial=row['first_partial'],
                  first_semantic=row['first_semantic'], determinism=row['determinism'],
                  receipt_matches=row['audited_process_sha256']==campaign.receipt(row,job),
                  archive=campaign.files.sha(record))
    campaign.files.write(campaign.HERE / 'FLOOR_40.json', result)
    assert index == 2069 and baseline['decisions'] == 627 and overlap == len(previous)
    assert result['floor'] >= 40 and result['receipt_matches'] and row['determinism']['matched']
    print(index, overlap, result['floor'], result['reason'], result['cause'], flush=True)

if __name__ == '__main__':
    run()
