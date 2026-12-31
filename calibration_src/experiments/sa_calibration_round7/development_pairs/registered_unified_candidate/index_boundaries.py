"""Publish the first incorrect boundary of each reproducible issue with a compact seekable index."""
import argparse
import gzip
import hashlib
import json
from collections import Counter
from pathlib import Path
from .batch import write_atomic

def sha(data):
    return hashlib.sha256(data).hexdigest()

def pack(result_path, snapshots, output):
    source = result_path.read_bytes()
    result = json.loads(source)
    cases = {r['index']: r for r in result['rows'] if r['flags']}
    paths = sorted((snapshots / result['signature']).glob('*.json'))
    if {int(p.stem) for p in paths} != set(cases):
        raise ValueError('Missing or unexpected first boundary')
    gaps, pages, lines, index = Counter(), Counter(), [], []
    for path in paths:
        record = json.loads(path.read_bytes())
        case = cases[int(path.stem)]
        if (record['index'] != case['index'] or record['route'] != case['record']
                or record['job']['seed'] != case['seed'] or record['signature'] != result['signature']
                or record['step'] != case['first'][0]):
            raise ValueError(f'Snapshot does not identify its registered first difference: {path}')
        line = json.dumps(record, separators=(',', ':'), sort_keys=True).encode()
        lines.append(line)
        page, gap = record['after']['page'], tuple(record['after']['gaps'])
        gaps[gap] += 1
        pages[page] += 1
        index.append(dict(index=case['index'], step=record['step'], page=page, gaps=gap, sha256=sha(line)))
    archive = gzip.compress(b'\n'.join(lines) + b'\n', mtime=0)
    write_atomic(output/'FIRST_BOUNDARIES.jsonl.gz',archive)
    manifest = dict(signature=result['signature'], cohort_sha256=sha(source), cases=len(index),
                    archive_sha256=sha(archive), pages=dict(pages.most_common()),
                    gaps=[dict(gaps=list(k), cases=n) for k,n in gaps.most_common()], index=index)
    write_atomic(output/'FIRST_BOUNDARIES.json',(json.dumps(manifest,indent=2)+'\n').encode())

if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('result',type=Path)
    parser.add_argument('snapshots',type=Path)
    parser.add_argument('output',type=Path)
    args=parser.parse_args()
    pack(args.result,args.snapshots,args.output)
