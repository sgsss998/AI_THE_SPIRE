"""Compare the same physical target and card instances on both sides of Dagger Throw."""
from copy import deepcopy
from . import native, review
from ..registered_looter_terminal.audit import RETAIL, read_packed


def card_objects(group, wire, state, known, reverse, stage):
    game = wire['game_state']
    combat = game['combat_state']
    for actual_key, model_key in (('hand', 'hand'), ('draw_pile', 'draw'), ('discard_pile', 'discard')):
        physical = list(combat[actual_key])
        encoded = state[model_key]
        if actual_key == 'hand' and stage == 2:
            chosen = game['screen_state']['selected']
            assert len(chosen) == len(state['selected']) == 1
            physical.insert(state['selected'][0], chosen[0])
        assert len(physical) == len(encoded)
        for item, row in zip(physical, encoded, strict=True):
            uid, sim_id = item['uuid'], row[1]
            assert item['id'] == group['names'][str(row[0])] and item['upgrades'] == row[2]
            assert known.setdefault(uid, sim_id) == sim_id and reverse.setdefault(sim_id, uid) == uid


def verify_branch(group, obs, replay):
    shield = group['shield']
    assert shield in (0, 4) and obs['shield'] == shield and obs['status'] == 'settled'
    assert obs['source'] == RETAIL and obs['source_journal'] == replay['journal_sha256'] and obs['prefix'] == 72
    model = group['states']
    wires = obs['states']
    frames = obs['phases']
    assert len(model) == len(wires) == 4 and frames
    actor = frames[0]['actors'][0]['object']
    assert all(len(f['actors']) == 1 and f['actors'][0]['object'] == actor and not f['actors'][0]['gone'] for f in frames)
    known, reverse, checked = {}, {}, []
    for i,(wire, state) in enumerate(zip(wires, model, strict=True)):
        game = wire['game_state']
        ui = ('NONE', 'HAND_SELECT', 'HAND_SELECT', 'NONE')[i]
        assert game['screen_type'] == ui and game['floor'] == 8
        physical, = game['combat_state']['monsters']
        powers = {p['id']:p['amount'] for p in physical['powers']}
        expected_hp = 113 if shield or i == 0 else 109
        expected_block = (5 + shield) if i == 0 else 0
        expected_sleep = bool(shield or i == 0)
        expected_metal = 8 if shield or i < 3 else 0
        assert physical['id'] == 'Lagavulin' and physical['max_hp'] == 113 and not physical['is_gone']
        assert physical['current_hp'] == state['hp'] == expected_hp
        assert physical['block'] == state['block'] + (shield if i == 0 else 0) == expected_block
        assert physical['intent'] == ('SLEEP' if expected_sleep else 'STUN')
        assert state['intent'] == (15 if expected_sleep else 16) and state['asleep'] == int(expected_sleep)
        assert powers.get('Metallicize', 0) == state['metal'] == expected_metal
        assert powers == (dict(Metallicize=8, Weakened=1) if expected_metal else dict(Weakened=1))
        assert state['weak'] == 1 and game['combat_state']['player']['energy'] == state['energy']
        assert state['menu'] == replay['rows'][72+i]['offered']
        original_hand = [c['uuid'] for c in game['combat_state']['hand']]
        original_selected = [c['uuid'] for c in game['screen_state'].get('selected',[])]
        matching = [f for f in frames if f['ui'] == ui and f['hand'] == original_hand and f['selected'] == original_selected and
                    f['actors'][0]['hp'] == expected_hp and f['actors'][0]['block'] == expected_block and f['actors'][0]['powers'] == powers]
        # CommunicationMod can deliver the post-confirm command before the next observer tick.
        # Random streams must match a recorded physical update with the same resolved target.
        if i == 3 and not matching:
            matching = [f for f in frames if f['ui'] == ui and f['actors'][0]['hp'] == expected_hp
                        and f['actors'][0]['block'] == expected_block and f['actors'][0]['powers'] == powers]
        assert matching and any(all(list(map(int,f[k])) == state['rng'][k] for k in ('ai','card','shuffle')) for f in matching)
        card_objects(group, wire, state, known, reverse, i)
        checked.append(dict(hp=expected_hp, block=expected_block, intent=physical['intent'], metallicize=expected_metal))
    picked = wires[2]['game_state']['screen_state']['selected'][0]
    final_pile = wires[-1]['game_state']['combat_state']['discard_pile']
    assert picked['id'] == 'AscendersBane' and picked['uuid'] in [c['uuid'] for c in final_pile]
    panel = [p for p in frames if p['ui'] == 'HAND_SELECT']
    assert panel and all(p['card_queue'] == 0 for p in panel)
    queues = {tuple(a.split('/')[0].split('.')[-1] for a in p['queue']) for p in panel}
    assert queues == ({('UseCardAction',)} if shield else {('UseCardAction','ChangeStateAction')})
    return dict(shield=shield, target_id=actor, states=checked, selected_uuid=picked['uuid'],
                matched_card_objects=len(known), original_panel_frames=len(panel), pending_queues=sorted(queues))


def run():
    from . import candidate
    import json,tarfile
    root=native.HERE
    db=native.louse.previous.campaign.files
    sig=candidate.interface_signature().state_sha256
    full=root/'originals/21.json.gz'
    trial=read_packed(full)
    baseline=read_packed(root.parent/'registered_combat_and_merchant_gifts/originals/21.json.gz')
    model=db.read(root/'MODEL.json')
    assert model['signature'] == sig == trial['signature']['state_sha256'] and model['replay'] == db.sha(full)
    assert model['journal'] == trial['journal_sha256'] == baseline['journal_sha256'] == db.sha(native.louse.archive(21)/'ACTIONS.jsonl')
    assert trial['naturally_replayed'] and trial['checked_original_inputs'] == trial['original_inputs'] == 117
    assert trial['field_group_checks'] == 2135 and trial['timer_mismatches'] == 0
    old,now=baseline['raw_exact_differences'],trial['raw_exact_differences']
    removed=[(z['index'],z['phase']) for z in old if z not in now]
    assert removed == [(73,'after'),(74,'before'),(74,'after'),(75,'before')] and len(old) == 18 and len(now) == 14
    branches=[];primary={}
    for b in model['branches']:
        p=root/f"ORIGINAL_shield_{b['shield']}.json.gz";primary[p.name]=db.sha(p);ob=read_packed(p)
        branches.append(verify_branch(b,ob,trial))
        altered=deepcopy(b);altered['states'][1]['metal']=0
        try:verify_branch(altered,ob,trial)
        except AssertionError:pass
        else:raise AssertionError('Incorrect pending Metallicize passed')
    assert [b['shield'] for b in branches]==[0,4]
    judged=review.review(trial);assert judged['passing_in_scope'] and not judged['remaining'] and len(judged['verified'])==12
    assert len(judged['prior_sleep']) == 2
    from ..registered_mushroom_fruit.channels import summarize
    checked=[dict(index=v['at'],phase=v['edge'],kind='state',rule=v.get('rule','Lagavulin sleep and WeakPower'),
                  capture=v['capture']) for v in judged['verified']]
    channels=summarize(trial,judged['remaining'],checked)
    assert channels['all_checks_pass'] and not channels['remaining']['actions']
    db.write(root/'REVIEWED.json',judged)
    endpoint,=trial['terminal_pairs']
    assert endpoint['native']==endpoint['model']==dict(hp=0,max_hp=66,gold=10,floor=8,act=1,won=False)
    source=root.parent/'registered_emerald_comparison/ORIGINAL_RANDOM21.tar.gz'
    with tarfile.open(source) as pack:
        seed=json.load(pack.extractfile('SEED.json'))
        assert seed['seed_argument'] is None and seed['seed']%(1<<64)==trial['seed']
    db.write(root/'AUDIT.json',dict(signature=sig,original_seed=seed['seed'],unsigned_seed=trial['seed'],inputs=117,
        groups=2135,raw_remaining=14,unexplained=0,baseline_groups=baseline['field_group_checks'],repaired=removed,
        branches=branches,model=db.sha(root/'MODEL.json'),originals=primary,source=db.sha(source),channels=channels,
        reviewed=db.sha(root/'REVIEWED.json'),replay=db.sha(full),terminal=endpoint))
    db.write(root/'FILES.json',{str(p.relative_to(root)):db.sha(p) for p in sorted(root.rglob('*')) if p.is_file()
                                and '__pycache__' not in p.parts and p.name!='FILES.json'})
    print(sig,len(removed),len(now),trial['field_group_checks'],flush=True)
if __name__=='__main__':run()
