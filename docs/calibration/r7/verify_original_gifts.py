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
    fixed=ROOT/'physical-v81-regression'
    with gzip.open(fixed/'games.jsonl.gz','rt') as stream:
        games=[json.loads(line) for line in stream]
    caps=read(fixed/'CONTINUED_CAPS.json')
    assert caps['original_archive_sha256']==sha256((fixed/'games.jsonl.gz').read_bytes()).hexdigest()
    assert {r['seed'] for r in caps['cases']}=={r['seed'] for r in games if r['reason']=='cap'}
    assert len(games)==704 and sum(g['reason']=='loss' for g in games)==693
    assert caps['naturally_completed']==11 and all(r['outcome']=='loss' for r in caps['cases'])
    assert sum(len(r['remaining_actions']) for r in caps['cases'])==269
    menus=read(fixed/'PHYSICAL_PARTIAL_MENUS.json')['cases']
    assert len(menus)==11 and sum(len(r['partial_menus']) for r in menus)==22
    assert all(r['incomplete_action_sets']==0 for r in caps['cases'])
    late=ROOT/'deep_state/historical_routes/current/build_paths/late_branches'
    route=read(late/'full-catalyst.json')
    assert route['ordinary_start'] and route['independent_replay'] and len(route['actions'])==1319
    assert route['end']['floor']==51 and route['end']['keys']==[1,1,1] and route['end']['hp']==7
    pair=read(late/'ORIGINAL_PAIR.json')
    assert pair['archive_sha256']==sha256((late/'VANILLA.json.gz').read_bytes()).hexdigest()
    assert (pair['frames'],pair['field_groups'],pair['field_differences'])==(10,118,0)
    collision=read(late/'PENDING_PAIR.json')['both_cases']
    assert all(collision[0][key]==collision[1][key] for key in ('S','A','next_S','action'))
    for damage in (40,400):
        with gzip.open(late/'nightmare_state'/f'VANILLA_{damage}.json.gz','rt') as original:
            states=json.load(original)['rows']
        assert len(states)==11 and states[9]['command']=='play 1 2'
        before=states[9]['snapshot']['game_state']; after=states[10]['snapshot']['game_state']
        assert before['combat_state']['monsters'][2]['current_hp']==320
        if damage==40:assert after['combat_state']['monsters'][2]['current_hp']==280
        else:assert after['room_phase']==after['screen_type']=='COMPLETE'
    pair=read(late/'nightmare_state/PAIR.json')
    assert pair['initial_deck_equal'] and pair['legal_original_branches']
    assert pair['candidate']['observation_dimension']==3652 and pair['candidate']['actions']==224
    relative=(late/'nightmare_state').relative_to(ROOT)
    public_sources=ROOT.parents[2]/'calibration_src/experiments/sa_calibration_round7'/relative
    source_files=(public_sources/'state.cpp',late/'nightmare_state/schema.json',public_sources/'edition.py')
    pins='|'.join(sha256(path.read_bytes()).hexdigest() for path in source_files)
    version=pair['parent']['state_sha256']+'+r7-card-instance-values-206-v1'+pins
    assert sha256(version.encode()).hexdigest()==pair['candidate']['state_sha256']
    for position in pair['pairs'].values():
        assert position['identical_masks'] and not position['old_changes'] and position['new_changes']
    for r in pair['original']:
        assert sha256((late/'nightmare_state'/r['archive']).read_bytes()).hexdigest()==r['original_sha256']
        expected=280 if r['amount']==40 else 0
        assert r['steps'][-1]['fields']['resulting_awakened_hp']==[expected,expected]
    camp=read(ROOT/'development_pairs/campfire_inventory/RESULT.json')
    assert (camp['registered'],camp['original_frames'],camp['original_commands'],camp['natural_clean'])==(29,258,229,20)
    linked=read(ROOT/'development_pairs/joint_choices/ORIGINAL_PAIRS.json')
    for key,count,frames in (('events',17,111),('campfires',29,258)):
        cases=linked['groups'][key]
        assert len(cases)==count and sum(r['frames'] for r in cases)==frames
        for r in cases:
            artifact=ROOT/'development_pairs/joint_choices'/key/(str(r['index'])+'.json')
            assert sha256(artifact.read_bytes()).hexdigest()==r['receipt']
    integrated=read(ROOT/'development_pairs/joint_choices/SEVEN_PROGRESS.json')
    assert integrated['signature']==linked['signature'] and integrated['completed']==7
    assert (sum(r['inputs'] for r in integrated['cases']),sum(r['original_groups'] for r in integrated['cases']))==(1442,26696)
    benchmark=ROOT/'discovery-courier-200-campfire-and-events'
    bench=read(benchmark/'RESULT.json');measure=read(benchmark/'TRIAGE.json')
    assert measure['counts']['natural_clean']==measure['deterministic_matches']==200
    assert measure['decisions']==32670 and bench['max_floor']==31
    for relative,pin in bench['shards'].items():assert sha256((benchmark/relative).read_bytes()).hexdigest()==pin
    print('Verified seven original games, 200 development games, 704 fixed outcomes and the floor 51 route.')
if __name__=='__main__':check()
