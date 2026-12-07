"""Verify two archived retail fights against a normal reset/step A193 session, with no GUI or RNG lookahead."""
import json
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace

from experiments.first_draw_order193.verify import one as first_hand
from experiments.ordinary_reward_inventory193.session import InventoryEngine, make_session
from experiments.public_hand_fees.comparison import hand_terms
from experiments.ordinary_reward_live193.decisions import model_public, native_public, tag
from experiments.ordinary_reward_live193.staging import HERE, PROJECT
from silent_env.native_compare import json_hash, load_native_capture


def read(path):
    return json.loads(path.read_bytes())


def records(path):
    return [json.loads(line) for line in path.read_bytes().splitlines()]


def receipts(site, session):
    attempts = records(session/'attempts.jsonl')
    events = {}
    for row in records(site/'fixture_control/actions.jsonl') + records(site/'reward_audit/commands.jsonl'):
        matches = [r for r in attempts if r.get('request_id') == row['request_id']]
        for phase in ('request_received', 'dispatch_intent', 'dispatched'):
            assert sum(r['event'] == phase for r in matches) == 1
        assert sum(r['event'] == 'attempt_result' and r.get('status') == 'observed_transition' for r in matches) == 1
        ix = row['before']['sequence']
        assert ix not in events
        events[ix] = dict(action=row['action_id'], transport='A193', request_id=row['request_id'],
                          before=row['before']['raw_hash'], after=row['after']['raw_hash'])
    for kind, aid in [('choose', 110), ('confirm', 172)]:
        d = read(site/f'reward_audit/gui_{kind}_dispatch.json')
        r = read(site/f'reward_audit/gui_{kind}_after.json')
        assert d['pid'] == read(site/'process_exit.json')['pid']
        assert d['chosen_uuid'] == r['chosen_uuid'] and r['bridge_policy_request'] is False
        assert r['snapshot']['sequence'] == d['before']['sequence'] + 1
        ix = d['before']['sequence']
        assert ix not in events
        events[ix] = dict(action=aid, transport='original_keyboard', uuid=d['chosen_uuid'],
                          before=d['before']['raw_hash'], after=r['snapshot']['raw_hash'])
    return events


def action_rows(vector):
    return [tuple(map(int, vector[i:i+6])) for i in range(322,706,6) if vector[i]]


def public_reward(g,n,f,backend,seen):
    ui, fields, v = g['screen_type'], n['public_ui']['fields'], f.state.vector
    if ui not in ('COMBAT_REWARD','CARD_REWARD'):
        return None
    assert f.page == ui
    rows = action_rows(v)
    if ui == 'CARD_REWARD':
        cm = [[x['id'], x['upgrades']] for x in g['screen_state']['cards']]
        assert [[c['id'], c['times_upgraded']] for c in fields['offered_cards']] == cm
        assert [[backend.CARD_IDS[r[1]-1],r[2]] for r in rows if r[0] == 1 and r[5]] == cm
        assert all(r[0] == 1 and r[4:] == (0,1) for r in rows)
        assert f.supported_actions[177] and g['screen_state']['skip_available']
        seen[:] = cm
        return dict(offers=cm)
    c = g['screen_state']['rewards']
    expected = [[r['reward_type'],r.get('gold')] for r in c]
    assert expected == [[r['type'],r.get('gold')] for r in fields['rewards']]
    visible = [r for r in rows if r[5]]
    assert [['GOLD',r[1]] if r[0]==4 else ['CARD', None] if r[0]==15 else ['unexpected',r[0]] for r in visible] == expected
    memory = [[backend.CARD_IDS[r[1]-1],r[2]] for r in rows if r[0]==1 and r[4:] == (1,0)]
    assert len(visible) + len(memory) == len(rows) and (not memory or memory == seen)
    assert all(r['cards_visibility'] == 'not_opened; intentionally omitted' for r in fields['rewards'] if r['type']=='CARD')
    return dict(overview=expected,previously_opened_offers=memory)


def verify(seed, *, engine_factory=InventoryEngine, session_factory=make_session):
    site = PROJECT/f'native_runtime/compact_fixture_ordinary_reward_seed{seed}'
    session, = (site/'bridge/sessions').iterdir()
    journal = session/'raw.jsonl'
    snapshots = {s['sequence']:s for s in records(journal)}
    events = receipts(site, session)
    start,end = min(events),max(events)+1
    assert start == 3 and sorted(events) == list(range(start,end))
    native_s = snapshots[start]['raw']['capture_alignment']['native_session']
    oracle = site/'native_oracle'/native_s/'native_oracle.jsonl'
    e = engine_factory()
    policy = session_factory(e)
    f = policy.reset(seed)
    backend = e._source._backend
    started = first_hand(seed)
    trace, seen = [], []
    for index in range(start,end+1):
        snap = snapshots[index]
        align = snap['raw']['capture_alignment']
        scope = dict(native_session=native_s, bridge_session=snap['session'], bridge_sequence=index,
                     native_after_sequence=snapshots[index-1]['raw']['capture_alignment']['native_record_sequence'],
                     native_through_sequence=align['native_record_sequence'])
        cap = load_native_capture(oracle, align['capture_id'], bridge_log=journal, scope=scope)
        n = cap.payload
        g = snap['raw']['game_state']
        assert cap.evidence['exact_capture_binding'] and cap.evidence['bracket_verified']
        assert cap.evidence['bridge_raw_sha256'] == snap['raw_hash'] == json_hash(snap['raw'])
        assert g['seed']==seed and g['ascension_level']==20 and g['class']=='THE_SILENT'
        assert n['public_ui']['kind']==g['screen_type'] and n['stable_decision']
        v=f.state.vector
        cm_resources = [g['current_hp'],g['max_hp'],g['gold'],g['floor']]
        assert [n['player']['hp'],n['player']['max_hp'],n['gold'],n['floor']] == cm_resources == list(v[:4])
        assert all(x['id']=='Potion Slot' for x in n['potions']+g['potions'])
        assert len(n['potions'])==len(g['potions'])==v[16]==2 and not any(v[17:22])
        native_deck = [(x['id'],x['times_upgraded'],x['uuid']) for x in n['master_deck']]
        assert [(c['id'],c['upgrades'],c['uuid']) for c in g['deck']]==native_deck
        assert len(set(c[2] for c in native_deck))==len(native_deck)==v[22]
        assert [(backend.CARD_IDS[int(v[k])-1],int(v[k+1])) for k in range(706,898,2) if v[k]]==[c[:2] for c in native_deck]
        held=[(tag(x['id']),x['counter']) for x in n['relics']]
        assert held==[(tag(x['id']),x['counter']) for x in g['relics']]
        assert held==[(tag(backend.RELIC_NAMES[int(v[k])-1]),int(v[k+1])-1) for k in range(32,112,2) if v[k]]
        row=dict(sequence=index, native_seq=align['native_record_sequence'], digest=snap['raw_hash'],
                 native_screen=g['screen_type'],model_page=f.page,hp=int(v[0]),gold=int(v[2]),deck=int(v[22]),relics=held, empty_potion_slots=2)
        if index==7:
            loc = snapshots[6]['raw']['game_state']['screen_state']['next_nodes'][1]
            assert [int(v[10]),int(v[11]),int(v[3])] == [loc['x'],loc['y'],1] == ([1,0,1] if seed==35 else [3,0,1])
            row['route'] = loc
        if g['screen_type']=='NONE':
            sim,original=model_public(e,f),native_public(g)
            discrepancies = {k:[original[k],sim[k]] for k in original if k!='hand' and original[k]!=sim[k]}
            hand=[[r[0],r[1]] for r in original['hand']]
            if hand != [r[:2] for r in sim['hand']]:
                discrepancies['hand']=[hand,[r[:2] for r in sim['hand']]]
            point=SimpleNamespace(game=g,payload=n,capture_id=align['capture_id'])
            pairs = [hand_terms(point,f,j) for j in range(len(hand))]
            if any(a!=b for a,b in pairs):discrepancies['cost_playability_target']=pairs
            piles = [len(g['combat_state'][k]) for k in ('draw_pile','discard_pile','exhaust_pile')]
            if piles!=list(v[1765:1768]):discrepancies['piles']=[piles,list(v[1765:1768])]
            row.update(combat_discrepancies=discrepancies,matched_hand_occurrences=sum(a==b for a,b in pairs),piles=piles)
        reward=public_reward(g,n,f,backend,seen)
        if reward is not None:row.update(reward)
        elif g['screen_type']=='MAP':
            row['native_current_node']=g['screen_state']['current_node']
            assert int(v[6]) == 5, (f.page, v[6])
            if index != 6:
                assert [int(v[10]),int(v[11])] == [g['screen_state']['current_node'][k] for k in ('x','y')]
        if index in events:
            evt=events[index]
            assert evt['before']==snap['raw_hash'] and evt['after']==snapshots[index+1]['raw_hash']
            aid=evt['action']
            assert f.supported_actions[aid]
            row.update(action=aid,transport=evt['transport'],receipt=evt.get('request_id'),native_target_uuid=evt.get('uuid'))
            f=policy.step(aid,frame_id=f.frame_id,action_version=f.action_version)
        trace.append(row)
    before_set={x['uuid'] for x in snapshots[end-2]['raw']['game_state']['deck']}
    after=snapshots[end]['raw']['game_state']['deck']
    assert before_set.issubset({c['uuid'] for c in after})
    added=[c['id'] for c in after if c['uuid'] not in before_set]
    assert added==(['Dagger Spray'] if seed==35 else [])
    diag = next(r for r in read(PROJECT/'experiments/compact_transitions193/COHORT.json')['new']['runs'] if r['seed']==seed)
    first=next(i for i,(a,b) in enumerate(zip([events[i]['action'] for i in sorted(events)],diag['actions'])) if a!=b)
    old_data=snapshots[3]['raw']['game_state']['deck']
    earned=snapshots[5]['raw']['game_state']['deck']
    upgrade_positions=[i for i,(old,new) in enumerate(zip(old_data,earned,strict=True),1) if old['upgrades']!=new['upgrades']]
    assert all(x['uuid']==y['uuid'] for x,y in zip(old_data,earned,strict=True))
    assert upgrade_positions==([3,6] if seed==35 else [])
    timeline=[]
    since=trace[-6]['native_seq']
    for entry in records(oracle):
        if entry['seq']<=since:continue
        typ=entry['kind']
        if typ in ('native_state','native_reward_card_selected','native_control_consumed','native_capture'):
            item=dict(native_seq=entry['seq'],kind=typ)
            if typ=='native_state':
                p=entry['data']['payload']; item.update(ui=p['public_ui']['kind'],deck=len(p['master_deck']),gold=p['gold'],admissible=p['decision_boundary'].get('admissible'))
            timeline.append(item)
    result=dict(seed=seed,bridge_session=session.name,oracle_session=native_s,actions=len(events),
                first_deviation_from_diagnostic=dict(zero_based_index=first,real=events[start+first]['action'],diagnostic=diag['actions'][first]),
                early_hands=started['rows'],upgraded_permanent_positions=upgrade_positions,
                trace=trace,native_reward_timeline=timeline,added_to_deck=added, process_exit=read(site/'process_exit.json'),
                files={str(p.relative_to(PROJECT)):sha256(p.read_bytes()).hexdigest() for p in (journal,oracle,session/'attempts.jsonl')})
    assert result['process_exit']['returncode']==143
    return result


if __name__=='__main__':
    findings=[verify(seed) for seed in (35,36)]
    out={'evidence_scope':'Two targeted original-game Silent A20 fights; ordinary rewards, two empty potion slots; one card claim and one skip.',
         'training_eligible':False,'runs':findings}
    (HERE/'RESULT.json').write_text(json.dumps(out,indent=2,ensure_ascii=False)+'\n')
    for r in findings:
        print(r['seed'], r['actions'], [(q['sequence'],list(q['combat_discrepancies'])) for q in r['trace'] if q.get('combat_discrepancies')])
