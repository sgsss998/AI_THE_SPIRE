"""Verify the nine-game evidence from the portable checkout using the standard library."""
import hashlib
import json
from pathlib import Path
import tarfile

ROOT=Path(__file__).resolve().parent

def read(p):
    return json.loads(p.read_bytes())

def verify():
    cases=ROOT/'development_pairs'
    overall=read(cases/'hexaghost_burn/full_originals/SUMMARY_9.json')
    assert overall['fully_matched']==8 and overall['original_actions']==2000
    assert overall['groups']==37053 and overall['maximum_floor']==25
    assert len({c['seed'] for c in overall['games']})==9
    assert all(c['hp']==0 and c['checked']==c['original'] for c in overall['games'])
    files=cases/'card_instances_fresh'
    ninth=read(files/'OUTCOMES_9.json')
    assert ninth['naturally_replayed'] and not ninth['full_state_passed']
    assert not ninth['field_differences'] and ninth['observations']==346
    assert ninth['field_counts']['living_enemies_with_intents']==269
    assert [r['index'] for r in ninth['legal_menu_differences']]==[238]
    effects=read(files/'LIVING_POWERS_9.json')
    assert effects['journal']==ninth['journal'] and effects['signature']==ninth['signature']
    assert (effects['frames'],effects['living_actors'],effects['differences'])==(269,428,[])
    attempts=read(files/'RETAIL_REPEAT_9.json')
    assert (attempts['overlap'],attempts['different_commands'],attempts['core_differences'])==(341,[],[])
    assert [d['index'] for d in attempts['raw_field_differences']]==[112]
    for i,prefix in [(8,83),(9,341)]:
        folder=ROOT/'background_native/development'/f'random{i:02d}'
        for archive,count,seeded in [(f'first{prefix}-portable.tar.gz',prefix,False),('retry-portable.tar.gz',overall['games'][i-1]['original'],True)]:
            with tarfile.open(folder/archive,'r:gz') as bag:
                def contents(n):return bag.extractfile(n).read()
                proof=json.loads(contents('PUBLICATION.json'))
                assert all(hashlib.sha256(contents(n)).hexdigest()==h for n,h in proof['members'].items())
                assert len(contents('ACTIONS.jsonl').splitlines())==count
                save=json.loads(contents('AUTOSAVE_SEED.json'))
                assert save['seed_set'] is seeded and save['seed']%(1<<64)==overall['games'][i-1]['seed']
                if seeded:
                    g=json.loads(contents('RESULT.json'))['terminal']['raw']['game_state']
                    assert g['screen_type']=='GAME_OVER' and g['current_hp']==0 and g['floor']==16
    fixed=read(cases/'hexaghost_terminal/RESULT.json')['replay']
    assert fixed['first_problem'] is None and fixed['passing_in_measured_scope'] and fixed['original_inputs']==213
    print('Verified nine distinct original seeds, 2,000 inputs, eight full passes and the documented ninth-game differences.')

if __name__=='__main__':verify()
