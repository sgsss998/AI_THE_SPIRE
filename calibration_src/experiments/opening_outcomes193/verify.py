"""Compare live Neow offer, payment, Leave and map with one continuing model session."""
from hashlib import sha256
import json
from pathlib import Path

from experiments.neow_talk_mask193.verify import prove_rules
from experiments.opening_outcomes193.native import CASES, EXPECTED, HERE, ROOT
from experiments.opening_outcomes193.session import DAMAGE_PRICE, MAX_HP_PRICE
from silent_env.native_compare import json_hash, load_native_capture
from silent_env.silent_a20 import PolicyEngine, make_session


def read(path):
    return json.loads(path.read_bytes())


def actions(mask):
    return [i for i, enabled in enumerate(mask) if enabled]


def native_leave(raw, n):
    g = raw['game_state']
    boundary = n['decision_boundary']
    ui = n['public_ui']
    if not (raw['ready_for_command'] and raw['available_commands'] == ['choose', 'key', 'click', 'wait', 'state']
            and g['screen_type'] == 'EVENT' and g['action_phase'] == 'WAITING_ON_USER'
            and not g['is_screen_up'] and g['room_type'] == 'NeowRoom' and not g.get('combat_state')
            and n['stable_decision'] and boundary['admissible'] and boundary['kind'] == 'NONCOMBAT_WAIT'
            and not boundary['reasons'] and n['selection'] is None
            and ui['kind'] == 'EVENT' and ui['decision_boundary'] and ui['fields']['event_class'] == 'com.megacrit.cardcrawl.neow.NeowEvent'):
        return None
    ds = boundary['diagnostics']
    if any(ds[key] for key in ('action_queue_size','monster_queue_size','card_queue_size','input_pending','popup_open','screen_up','peeking','auto_closing','screen_blocked','using_card')):
        return None
    if ([p['id'] for p in n['potions']] != ['Potion Slot']*2
            or [p['id'] for p in g['potions']] != ['Potion Slot']*2
            or any(p['can_use'] or p['can_discard'] for p in g['potions'])):
        return None
    if (ui['fields']['dialogs'] != [{'options':[{'is_disabled':False,'msg':'[Leave]','slot':0}], 'type':'room','wait_for_input':True}]
            or g['choice_list'] != ['leave'] or g['screen_state']['options'] != [{'choice_index':0,'disabled':False,'label':'Leave','text':'[Leave]'}]):
        return None
    return [110]


def check_case(kind):
    name, _, _, seed = CASES[kind]
    site = ROOT/'native_runtime'/name
    ctl = site/'fixture_control'
    process, exit_record, receipt = [read(site/path) for path in ('process.json','process_exit.json','fixture_receipt.json')]
    assert process['pid'] == exit_record['pid'] and exit_record['returncode'] == 143
    assert receipt['initializations'] == 1 and receipt['starting_wallet'] == receipt['configured_wallet'] == 99
    assert receipt['reservation']['launch_id'] == process['launch_id'] and not read(ctl/'header.json')['natural_start_charged']
    steps = [json.loads(line) for line in (ctl/'actions.jsonl').read_bytes().splitlines()]
    assert [(r['action_id'],r['command']) for r in steps] == [(110,'choose 0'),(112,'choose 2'),(110,'choose 0')]
    engine=PolicyEngine()
    policy=make_session(engine)
    f=policy.reset(seed)
    base_game=engine._source._env
    before_deck=None
    history=[]
    for i, expected_page in enumerate(('NEOW_TALK','NEOW_OFFERS','NEOW_RESULT','DELEGATED')):
        point=ctl/'observations'/f'{i:04d}'
        snap=read(point/'bridge_snapshot.json')
        align=snap['raw']['capture_alignment']
        witness=load_native_capture(point/'native_prefix.jsonl',align['capture_id'],bridge_log=point/'bridge_prefix.jsonl',
                                    scope=read(point/'evidence.json')['native']['source_scope'])
        assert witness.evidence['exact_capture_binding'] and witness.evidence['bracket_verified']
        assert witness.evidence['bridge_raw_sha256']==snap['raw_hash']==json_hash(snap['raw'])
        if i:
            r=read(ctl/f'attempt_{i:04d}.json')
            assert r['request_id']==steps[i-1]['request_id'] and r['status']=='observed_transition'
            assert r['before']['raw_hash']==history[-1]['bridge_hash'] and r['after']['raw_hash']==snap['raw_hash']
        n=witness.payload;g=snap['raw']['game_state'];v=f.state.vector
        resources=tuple(n['player'][k] for k in ('hp','max_hp'))+(n['gold'],)
        assert resources == (g['current_hp'],g['max_hp'],g['gold']) == tuple(v[:3]) == ((59,66,99) if i<2 else EXPECTED[kind])
        assert f.page==expected_page and f.engine_steps==int(i>=2) and base_game is engine._source._env
        assert g['class']=='THE_SILENT' and (g['seed'],g['ascension_level'],g['floor'])==(seed,20,0)
        deck=[(c['id'],c['uuid'],c['upgrades']) for c in g['deck']]
        assert deck==[(c['id'],c['uuid'],c['times_upgraded']) for c in n['master_deck']]
        if before_deck is None:before_deck=deck
        assert deck==before_deck and len({c[1] for c in deck})==13
        assert [(engine._source._backend.CARD_IDS[int(v[j])-1],int(v[j+1])) for j in range(706,732,2)]==[(c,u) for c,_,u in deck]
        assert all([r['id'] for r in obj['relics']]==['Ring of the Snake'] and [p['id'] for p in obj['potions']]==['Potion Slot']*2 for obj in (n,g))
        if i==1:
            assert v[2988:2997] == (DAMAGE_PRICE if kind=='damage' else MAX_HP_PRICE)
            assert g['choice_list'][2] == ('take 15 damage gain 250 gold' if kind=='damage' else 'lose 6 max hp gain 250 gold')
        if i==2:
            assert native_leave(snap['raw'],n) == actions(f.supported_actions) == actions(f.policy_mask) == [110]
        if i==3:
            assert policy.route_columns(frame_id=f.frame_id)==tuple(q['x'] for q in g['screen_state']['next_nodes'])
        history.append(dict(page=f.page,resources=resources,engine_steps=f.engine_steps,bridge_hash=snap['raw_hash'],
                            capture=witness.evidence['capture_id'],model_mask=actions(f.policy_mask) if f.policy_mask is not None else None))
        if i<3:
            f=policy.step(steps[i]['action_id'],action_version=f.action_version,frame_id=f.frame_id)
    return dict(seed=seed, frames=history, permanent_cards=13, independent_original_starts=1)


def verify():
    # Re-check the installed original mod's exact action-dispatch and inventory rules.
    original_rules = prove_rules()
    return dict(original_command_rules=original_rules, pairs={k:check_case(k) for k in CASES}, training_eligible=False)


if __name__=='__main__':
    data=verify()
    (HERE/'RESULT.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
    print({k:[r['resources'] for r in p['frames']] for k,p in data['pairs'].items()})
