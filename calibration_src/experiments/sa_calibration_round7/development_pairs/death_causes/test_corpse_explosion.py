import json
from pathlib import Path
from experiments.sa_calibration_round7.development_pairs.death_causes import cohort,edition,branches,blast
from experiments.sa_calibration_round7.development_pairs.following_combat.capture import replay

def read(name):
    return cohort.campaign.read(cohort.HERE/name)

def test_whole_registered_development_cohort_and_disjoint_causes():
    data=read('REGISTERED.json')
    assert data['v76']['total']==1028 and data['v78']['total']==540
    assert len(data['v78']['death'])==162 and set(data['v76']['death'])==set(data['v78']['death'])
    groups=read('GROUPS.json')['groups']
    assert set(data['v78']['death'])=={r['index'] for rows in groups.values() for r in rows}
    assert len(groups['corpse_explosion'])==len(groups['angry_gremlin'])==29
    assert len(groups['new_block_on_lethal_hit'])==12 and len(groups['existing_block_choked_louse'])==6

def test_directed_retail_damage_and_curl_rules():
    evidence=read('ORIGINAL.json')
    assert len(evidence['cases'])==29 and len(evidence['curl'])==12
    for c in evidence['cases']:
        at=c['victim'];amount=c['input'][at][2]*c['stacks']
        assert c['retail_matrix']==[amount]*len(c['input'])
        assert [hp for hp,_ in c['retail_hp_block']]==[hp for hp,_ in c['observed_terminal_hp_and_block']]
    for kind,hit,pas,block in evidence['curl']:
        assert hit==pas and int(block)==(10 if kind=='NORMAL' and int(hit)==3 else 0)

def test_all_real_attack_targets_and_public_corpse_block():
    for i,expected in [(5287,10),(5676,11)]:
        case=read(f'cases/{i}.json')
        new=branches.verify(i)
        _,_,frame=replay(edition,case['job'],case['prefix'])
        at=new['dead'][0]
        assert new['public_corpse']==[(at,0,expected)] and frame.state.vector[993+52*at+3]==0
        assert all(r['target']!=at for r in new['branches'])
        assert case['last_after']['rows']['rows'][at]['block']==expected

def test_wrong_victim_and_live_kernel_alias_cannot_change_physical_status():
    r=read('cases/804.json')
    e,s,f=replay(edition,r['job'],r['prefix'][:-1]);live=e._source._env
    data=tuple(live.observe())
    for reset,slot in ((live,0),(live.clone(),1)):
        try:
            blast.counter().without_blast(live,reset,slot,1)
        except ValueError:
            pass
        else: raise AssertionError('Incorrect source was accepted')
        assert tuple(live.observe())==data

def test_every_published_action_and_the_other_unresolved_inputs_have_receipts():
    rows=read('verified/BRANCHES.json')
    assert rows['signature']==edition.interface_signature().state_sha256
    assert len(rows['cases'])==29 and sum(len(row['branches']) for row in rows['cases'])==141
    for case in rows['cases']:
        assert len({b['physical'] for b in case['branches']})==len(case['branches'])
        assert all(b['target'] not in case['dead'] for b in case['branches'])
    alternatives=read('verified/ALTERNATIVES.json')
    assert {r['task']['task_name'] for r in alternatives}=={'DISCARD','RETAIN','NIGHTMARE'}
    assert len(alternatives)==3
    comparison=read('OVERLAP.json')
    assert len(comparison['cases'])==29 and all(c['same_physical'] and not c['legal'] for c in comparison['cases'])
    assert len(comparison['other_mechanisms'])==4
    assert all(old==new for old,new in comparison['other_mechanisms'].values())

def test_entire_registered_routes_retain_their_prefix_and_repeat():
    rows=read('verified/ROUTES.json')
    assert rows['signature']==edition.interface_signature().state_sha256 and len(rows['cases'])==29
    assert all(r['old_prefix_preserved'] and r['after']['repeat'] for r in rows['cases'])
    losses=[r for r in rows['cases'] if r['after']['reason']=='loss']
    assert len(losses)==23 and len([r for r in losses if not r['after']['flagged']])==22
    assert {r['index'] for r in read('verified/ENDPOINTS.json')}=={8112,9266,9420}
