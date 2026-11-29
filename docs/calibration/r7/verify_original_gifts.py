"""Verify the published original observations, seven full replays and the development benchmark."""
import gzip
from hashlib import sha256
import json
from pathlib import Path
import tarfile

ROOT=Path(__file__).resolve().parent
def read(path):return json.loads(path.read_bytes())
def check():
    tests=ROOT/'development_pairs/neow_rare_timing'
    full=read(tests/'SEVEN_ORIGINALS.json')
    rows=full['cases']
    assert [r['game'] for r in rows]==list(range(1,8))
    assert (sum(r['inputs'] for r in rows),sum(r['original_groups'] for r in rows),sum(r['states'] for r in rows))==(1442,26696,1449)
    assert all(r['reason']=='loss' and not r['panache']['mismatches'] and r['worker_geometry']['observation']==3446 for r in rows)
    native=ROOT/'background_native/development/random07'
    receipt=read(native/'REPORT.json');replay=read(tests/'SEVENTH.json')
    assert receipt['generated_by_original'] and not receipt['original_seed_set'] and not receipt['official_holdout']
    assert (receipt['floor'],receipt['hp'],receipt['gold'])==(7,0,22)
    assert receipt['trace_sha256']==replay['journal_sha256'] and replay['naturally_replayed'] and replay['first_problem'] is None
    assert replay['seed']==rows[-1]['seed']==receipt['seed'] and replay['signature']['state_sha256']==full['signature']
    archive=native/'random07-portable.tar.gz'
    assert sha256(archive.read_bytes()).hexdigest()==full['portable_sha256']
    with tarfile.open(archive,'r:gz') as files:
        publication=json.loads(files.extractfile('PUBLICATION.json').read())
        assert publication==read(native/'PUBLICATION.json')
        for name,expected in publication['members'].items():
            assert sha256(files.extractfile(name).read()).hexdigest()==expected
        outcome=json.loads(files.extractfile('RESULT.json').read())
        assert outcome['status']=='natural_terminal' and outcome['actions']==replay['checked_original_inputs']==103
    for p in sorted(tests.glob('RETAIL_*.json')):
        real=read(p)
        pending=[f['pending'][0] for f in real['frames'] if len(f['pending'])==1]
        assert pending and pending[0]==real['rows'][2]['deck'][-1]==real['rows'][3]['deck'][-1]
        assert real['only_leave'] and real['early_frame']<real['settled_frame']
    camp=ROOT/'discovery-courier-200-v81'
    with gzip.open(camp/'shard-0000.jsonl.gz','rt') as a,gzip.open(camp/'shard-0001.jsonl.gz','rt') as b:
        games=[json.loads(s) for stream in (a,b) for s in stream]
    assert len(games)==200 and all(r['reason']=='loss' and r['determinism']['matched'] for r in games)
    triage=read(camp/'TRIAGE.json')
    assert triage['counts']['natural_clean']==200 and triage['decisions']==32670
    print('Seven original games, 1442 inputs, 26696 field groups, 200 development games verified.')
if __name__=='__main__':check()
