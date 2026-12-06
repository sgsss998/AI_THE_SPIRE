"""Verify the original death menu, final public decision and actual terminal mismatch."""
import gzip
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ORIGINAL = HERE.parents[1] / 'background_native/development/random10/recording'

def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()

def read(path):
    return json.loads(path.read_bytes())

def verify():
    replay = json.loads(gzip.decompress((HERE/'RAW_10.json.gz').read_bytes()))
    result = read(ORIGINAL/'RESULT.json')
    rows = [json.loads(line) for line in (ORIGINAL/'ACTIONS.jsonl').open()]
    end = rows[-1]
    assert end['index'] == len(rows) == replay['checked_original_inputs'] == 117
    assert digest(ORIGINAL/'ACTIONS.jsonl') == replay['journal_sha256']
    assert replay['naturally_replayed'] and end['legal'] == [170] and end['command'] == 'end'
    assert end['after']['raw_hash'] == result['terminal']['raw_hash']
    sources = {side:end[side]['raw']['capture_alignment']['capture_id'] for side in ('before','after')}
    by_capture = {}
    for file, sha in result['native_logs'].items():
        path = ORIGINAL/file
        assert digest(path) == sha
        with path.open() as f:
            for line in f:
                entry = json.loads(line)
                data = entry['data']
                if entry['kind']=='native_capture' and data['capture_id'] in sources.values():
                    assert data['pre_native_sha256']==data['post_native_sha256'] and data['observed_bracket_equal']
                    by_capture[data['capture_id']] = data
    assert len(by_capture)==2
    real = {}
    original_rows = {}
    for side,capture_id in sources.items():
        packet = end[side]['raw']
        capture = by_capture[capture_id]
        game = packet['game_state']
        combat = game['combat_state']
        native = capture['pre']
        legal = native['independent_legal_actions']
        real[side] = dict(
            capture=capture_id, source_hash=end[side]['raw_hash'], native_source_hash=capture['pre_native_sha256'],
            hp=game['current_hp'], max_hp=game['max_hp'], block=combat['player']['block'], gold=game['gold'], floor=game['floor'],
            screen=game['screen_type'], game_screen=native['screen'], screen_state=game['screen_state'],
            native_boundary=legal['boundary']['kind'], native_semantic_actions=legal['semantic_actions'],
            native_action_scope=legal['status'], raw_commands=packet['available_commands'],
            cards=[dict(id=c['id'],playable=c['is_playable']) for c in combat['hand']],
            potions=[p['id'] for p in game['potions']],
            monsters=[{k:m[k] for k in ('id','current_hp','is_gone','intent','move_adjusted_damage','move_hits','powers')} for m in combat['monsters']])
        original_rows[side] = dict(packet=end[side],independent_native_capture=capture)
    before,after=real['before'],real['after']
    assert before['cards']==[{'id':'Dazed','playable':False}]*4 and before['potions']==['Potion Slot']*2
    assert before['hp']==10 and before['block']==0 and before['native_semantic_actions']==[{'type':'end'}]
    assert before['native_boundary']=='COMBAT_WAIT' and after['native_boundary']=='TERMINAL' and after['game_screen']=='DEATH'
    assert after['hp']==0 and after['screen_state']=={'score':68,'victory':False}
    assert set(after['raw_commands'])=={'proceed','key','click','wait','state'} and not after['native_semantic_actions']
    assert real['after']['monsters'][2]['move_adjusted_damage']==10 and real['after']['monsters'][2]['move_hits']==1
    model = replay['last_decision_pair']
    assert not model['before']['done'] and model['before']['legal_actions']==[170]
    assert model['after']['done'] and model['after']['legal_actions']==[]
    assert replay['terminal_pairs'][0]['model']==replay['terminal_pairs'][0]['native']
    first = replay['first_problem']
    assert first['index']==117 and first['phase']=='after' and set(first['fields'])=={'enemy_intents','incoming','corpse_powers'}
    assert not replay['rows'][-1]['before'] and replay['rows'][-1]['after']==first['fields']
    evidence = gzip.compress(json.dumps(original_rows,separators=(',',':'),ensure_ascii=False).encode(),mtime=0)
    (HERE/'TENTH_ORIGINAL_TERMINAL.json.gz').write_bytes(evidence)
    adjudicated = dict(seed=replay['seed'], signature=replay['signature'],input=117, command=end['command'], raw_first_mismatch=first,
                       original=real, model=model, measured_final_outcome=replay['terminal_pairs'][0], source_logs=result['native_logs'],
                       final_gameplay_choices_on_both_sides=0, visible_score_screen_continuation=True,
                       verdict='The three enemy-state field differences occur only after the lethal turn. Neither side has a decision that can change the run outcome.')
    (HERE/'TENTH_TERMINAL.json').write_text(json.dumps(adjudicated,ensure_ascii=False,indent=2)+'\n')
    return adjudicated
if __name__=='__main__':
    print(verify()['verdict'])
