"""Validate the randomly generated original seed and actual terminal scene independently of the simulator record."""
from collections import Counter
import gzip,hashlib,json,sys
from pathlib import Path
from ..hexaghost_burn.full_games import source
from ..card_instances_fresh.coverage import measured_original
from . import compare

HERE=Path(__file__).resolve().parent

def run(i):
    if not 1<=i<=10:raise ValueError('Unregistered original case')
    dest=source(i);load=lambda n:json.loads((dest/n).read_bytes())
    r=compare.run(dest,i);end=load('RESULT.json')['terminal']['raw']['game_state'];seed=load('AUTOSAVE_SEED.json');start=load('START_INPUT.json')
    assert start['seed_argument'] is None and seed['seed_set'] is False and load('RESULT.json')['status']=='natural_terminal'
    assert r['seed']==end['seed']%(1<<64) and r['journal_sha256']==hashlib.sha256((dest/'ACTIONS.jsonl').read_bytes()).hexdigest()
    if r['naturally_replayed']:
        assert len(r['terminal_pairs'])==1
        pair=r['terminal_pairs'][0]
        assert pair['native']==dict(hp=end['current_hp'],max_hp=end['max_hp'],gold=end['gold'],floor=end['floor'],act=end['act'],won=bool(end['screen_state']['victory']))
        if r['passing_in_measured_scope']:assert pair['model']==pair['native']
    assert len(r['rows'])<=r['original_inputs'] and r['checked_original_inputs']<=r['original_inputs']
    if r['naturally_replayed']:assert r['checked_original_inputs']==r['original_inputs'] and r['rows'][-1]['original_after_hash']==load('RESULT.json')['terminal']['raw_hash']
    reduced=dict(r);data=json.dumps(reduced,ensure_ascii=False,separators=(',',':')).encode();blob=gzip.compress(data,mtime=0);f=HERE/f'RAW_{i:02}.json.gz';f.write_bytes(blob)
    issue=r['first_problem'];clean=r['checked_original_inputs'] if not issue else max(0,min(r['checked_original_inputs'],issue['index']-1))
    measured=measured_original(dest,r['original_inputs'],clean)
    out=dict(**measured,game=i,edition=r['edition'],signature=r['signature']['state_sha256'],width=r['signature']['observation_dimension'],blank_seed_start=start['seed_argument'],seed_set=seed['seed_set'],
             terminal_pairs=r['terminal_pairs'],last_decision_pair=r['last_decision_pair'],actual_end=dict(floor=end['floor'],hp=end['current_hp'],max_hp=end['max_hp'],gold=end['gold'],screen=end['screen_type'],room_type=end['room_type'],screen_state=end['screen_state']),
             replayed=r['checked_original_inputs'],compared_groups=r['field_group_checks'],per_group=r['measured_fields'],distinct_states=r['distinct_checked_native_states'],
             extra_timer_receipts=r['timer_observations'],extra_timer_mismatches=r['timer_mismatches'],actual_action_checks=sum('action_review' in z for z in r['rows']),
             additional_casts=len(r['observed_card_invocations']),naturally_replayed=r['naturally_replayed'],passed=r['passing_in_measured_scope'],
             first_problem=issue,remaining=r['unbound_or_different'],raw_hash=hashlib.sha256(blob).hexdigest(),
             evidence={n:hashlib.sha256((dest/n).read_bytes()).hexdigest() for n in ('ACTIONS.jsonl','AUTOSAVE_SEED.json','START_INPUT.json','RESULT.json')})
    (HERE/f'RESULT_{i:02}.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print(i,out['replayed'],out['compared_groups'],out['passed'],issue,flush=True)

if __name__=='__main__':
    for arg in sys.argv[1:]:run(int(arg))
