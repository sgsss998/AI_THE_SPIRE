"""Independently reconcile one complete 367-game replay with its original inputs."""
import argparse
from collections import Counter
import gzip
import hashlib
import json
from pathlib import Path

from preflight import CENSUS_SHA, DATA, MANIFEST_SHA, RUN, require, verified_bytes


def flags(row):
    found = []
    if row['reason'] not in ('win', 'loss'):
        found.append('hard')
    if row['first_partial'] is not None:
        found.append('incomplete')
    if row['first_semantic'] is not None:
        found.append('semantic')
    if not row['determinism']['matched']:
        found.append('nondeterminism')
    return found


def first_issue(row):
    events = []
    partial = row['first_partial']
    if partial:
        events.append((partial['step'], 'menu', sorted(partial['after']['gaps'])))
    semantic = row['first_semantic']
    if semantic:
        events.append((semantic['step'], 'rule', sorted({x['kind'] for x in semantic['findings']})))
    if row['reason'] not in ('win', 'loss'):
        events.append((len(row['actions']), 'end', sorted(row['cause'] or [row['reason']])))
    if not events:
        return None
    # A transition can raise a semantic difference and a menu gap at the same step.
    step = min(e[0] for e in events)
    return step, [f'{kind}: {", ".join(labels)}' for n, kind, labels in events if n == step]


def audit(result_path):
    totals, first_labels, clean_prefix = Counter(), Counter(), Counter()
    raw_result = result_path.read_bytes()
    result = json.loads(raw_result)
    census = json.loads(verified_bytes(DATA / 'development_pairs/development_census/CENSUS_10000.json', CENSUS_SHA))
    jobs = json.loads(verified_bytes(RUN / 'manifest.json', MANIFEST_SHA))['jobs']
    expected = set(census['indices'])
    rows = {row['index']: row for row in result['rows']}
    require(len(result['rows']) == result['count'] == len(expected) == 367 and set(rows) == expected,
            'Missing or duplicate replay indices')
    require(result['source_manifest'] == MANIFEST_SHA and
            (result['shard'], result['shards']) == (0, 1), 'Wrong replay input')
    require(result_path.parent.name == result['runner'] and result_path.parent.parent.name == result['signature'],
            'Replay path and signed run identity disagree')
    for name, digest in census['shards'].items():
        archive = verified_bytes(RUN / name, digest)
        offset = int(name.split('-')[1].split('.')[0]) * 100
        for index, line in enumerate(gzip.decompress(archive).splitlines(), offset):
            if index not in expected:
                continue
            old, entry = json.loads(line), rows[index]
            route = result_path.parent / 'routes' / f'{index:04}.json.gz'
            saved = json.loads(gzip.decompress(verified_bytes(route, entry['record'])))
            ident, new = saved['identity'], saved['row']
            require(ident == dict(job=jobs[index], original_trace=old['trace_sha256'], manifest=MANIFEST_SHA,
                                  signature=result['signature']), f'Changed registration at {index}')
            require(new['seed'] == old['seed'] == jobs[index]['seed'] and new['strategy'] == jobs[index]['strategy']
                    and new['process_rng']['process_initial_words'] == jobs[index]['process_rng']['initial_words']
                    and new['determinism']['checked'] and new['trace_sha256'] == entry['trace']
                    and new['audited_process_sha256'] == entry['receipt'], f'Changed replay data at {index}')
            finding = flags(new)
            require(finding == entry['flags'], f'Replay classification differs at {index}')
            totals['+'.join(finding) or 'clean'] += 1
            issue = first_issue(new)
            if issue:
                # Count the game once; preserve every reason tied for the first decision.
                first_labels[' | '.join(issue[1])] += 1
            elif not finding:
                old_step, _ = first_issue(old)
                a, b = old['actions'], new['actions']
                same = a[:old_step] == b[:old_step]
                clean_prefix['same_old_action_prefix' if same else 'changed_before_old_issue'] += 1
    require(dict(totals) == result['counts'], 'Summary differs from replay files')
    return dict(signature=result['signature'], runner=result['runner'],
                report_sha256=hashlib.sha256(raw_result).hexdigest(), source_manifest=MANIFEST_SHA,
                unique_jobs=len(rows), counts=dict(totals), clean_prefix_comparison=dict(clean_prefix),
                first_issues=dict(first_labels.most_common()))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('result', type=Path)
    args = parser.parse_args()
    print(json.dumps(audit(args.result), indent=2, ensure_ascii=False))
