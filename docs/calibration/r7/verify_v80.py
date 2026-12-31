"""Recompute the published counts from the six retail recordings, the sealed 200 and retained failures."""
from hashlib import sha256
from pathlib import Path
import gzip,json

root=Path(__file__).resolve().parent
def read(path):
    return json.loads(path.read_bytes())

def verify():
    edition=root/'development_pairs/v80'
    recordings=[read(p) for p in sorted((edition/'originals').glob('random*/COMPARISON.json'))]
    assert len({row['seed'] for row in recordings})==6
    assert all(row['passing_in_measured_scope'] and row['first_problem'] is None
               and row['original_inputs']==row['checked_original_inputs'] for row in recordings)
    assert sum(row['original_inputs'] for row in recordings)==1339
    assert sum(row['field_group_checks'] for row in recordings)==24800
    runs=root/'discovery-courier-200-v80'
    result=read(runs/'RESULT.json')
    manifest=runs/'manifest.json'
    assert sha256(manifest.read_bytes()).hexdigest()==result['manifest_sha256']
    records=[]
    for name,expected in sorted(result['shards'].items()):
        archive=(runs/name).read_bytes()
        assert sha256(archive).hexdigest()==expected
        records.extend(json.loads(line) for line in gzip.decompress(archive).splitlines())
    assert len(records)==len({r['seed'] for r in records})==200
    assert [(r['seed'],r['strategy']) for r in records]==[(r['seed'],r['strategy']) for r in read(manifest)['jobs']]
    assert sum(len(r['actions']) for r in records)==32670
    assert all(r['reason']=='loss' and r['determinism']['matched'] and r['first_partial'] is None and r['first_semantic'] is None for r in records)
    controls=read(edition/'RETAINED.json')['cases']
    assert len(controls)==34 and sum(not r['after']['flagged'] for r in controls)==27
    assert all(r==read(edition/('REPLAY_'+r['label']+'.json')) for r in controls)
    shuffled=next(r['after'] for r in controls if r['label']=='1073')
    assert (shuffled['reason'],shuffled['floor'],shuffled['actions'],shuffled['flagged'])==('loss',6,171,False)
    print('v80: 6 original games, 1339 actions, 24800 checks; 200 clean development games; 27/34 retained episodes clean')

if __name__=='__main__':
    verify()
