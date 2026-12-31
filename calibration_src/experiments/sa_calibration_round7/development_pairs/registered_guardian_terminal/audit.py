"""Compare the original lethal and surviving Twin Slams with the physical and public results."""
from copy import deepcopy
from . import model,louse_audit
from ..registered_looter_terminal import audit as reader
from ..registered_rewards_and_guardian import edition as combined

HERE=model.HERE
files=model.campaign.files


def check(row, native, journal):
    delta=row['delta']
    assert delta in (0,4) and native['executed']==306 and native['control_hp']==delta
    assert native['journal']==journal and native['source']==reader.RETAIL and native['status']=='settled'
    assert native['fixture_sources']['Guardian.java']==files.sha(HERE/'Guardian.java')
    fixed=deepcopy(native['before'])
    g=fixed['game_state']
    g['current_hp']+=delta
    g['combat_state']['player']['current_hp']+=delta
    assert fixed==native['fixed']
    phases=native['phases']
    before,end=row['before'],row['after']
    first=phases[0]
    assert first['hp']==before['hp']+delta==3+delta and first['block']==before['block']==6
    assert first['damage']==6 and first['move']==4 and first['intent']=='ATTACK_BUFF'
    assert first['powers']==before['powers']=={'Sharp Hide':4,'Weakened':1}
    assert row['initial_monster'][7:10]==[2,6,2]
    after=native['after']['game_state']
    monster,=after['combat_state']['monsters']
    assert (after['gold'],after['floor'],monster['current_hp'],monster['block'])==(106,16,53,0)
    assert end['gold']==106 and end['enemy_hp']==53 and end['enemy_block']==0 and end['block']==0
    assert end['hp']==row['observed_hp']==after['current_hp']==(1 if delta else 0)
    assert end['powers']=={p['id']:p['amount'] for p in monster['powers']}
    assert all(tuple(map(int,x['ai']))==tuple(end['ai'])==tuple(before['ai']) for x in phases)
    assert (monster['move_id'],monster['last_move_id'],monster['move_base_damage'],monster['move_hits'])==(5,4,5,4)
    assert end['move']=='THE_GUARDIAN_WHIRLWIND' and end['last']=='THE_GUARDIAN_TWIN_SLAM'
    assert any(x['current']=='DamageAction' and 'RemoveSpecificPowerAction' in x['queue'] and 'ApplyPowerAction' in x['queue'] for x in phases)
    if delta:
        assert not row['done'] and 170 in row['legal'] and after['screen_type']=='NONE'
        assert end['powers']=={'Mode Shift':60} and phases[-1]['powers']==end['powers']
        assert phases[-1]['move']==5 and phases[-1]['damage']==monster['move_adjusted_damage']==5
        assert row['final_monster'][7:10]==[1,5,4] and row['final_monster'][34]==60 and row['final_monster'][43]==0
    else:
        assert row['done'] and not row['legal'] and after['screen_type']=='GAME_OVER'
        assert end['powers']=={'Sharp Hide':4,'Weakened':1}
        assert all(x['powers']==first['powers'] for x in phases)
        assert monster['intent']==phases[-1]['intent']=='ATTACK_BUFF' and monster['move_adjusted_damage']==6
        assert row['final_monster'][7:10]==[2,6,2] and row['final_monster'][34]==0 and row['final_monster'][43]==4
    return dict(added_hp=delta,original_hp=after['current_hp'],physical_hp=end['hp'],powers=end['powers'],
                actual_move_hits=2,next_move=monster['move_id'],next_move_hits=monster['move_hits'],
                public_intent=row['final_monster'][7:10],original_intent=monster['intent'],ai=end['ai'],
                original_ticks_with_changes=len(phases),physical_pending=end['queue'])


def run():
    path=HERE.parent/'registered_rewards_and_guardian/originals/14.json.gz'
    replay=reader.read_packed(path)
    assert replay['signature']['state_sha256']==combined.interface_signature().state_sha256
    assert replay['naturally_replayed'] and replay['original_inputs']==replay['checked_original_inputs']==307
    assert replay['field_group_checks']==5837 and replay['distinct_checked_native_states']==308
    published=files.read(HERE/'CORRECTED.json')
    scoped=model.branches(combined)
    files.write(HERE/'COMBINED_MODEL.json',scoped)
    scoped=files.read(HERE/'COMBINED_MODEL.json')
    assert scoped['branches']==published['branches'] and scoped['journal']==replay['journal_sha256']
    old=files.read(HERE/'MODEL.json')
    positive=[]
    rejected=[]
    for i,row in enumerate(scoped['branches']):
        d=row['delta'];native=reader.read_packed(HERE/f'RETAIL_plus{d}.json.gz')
        positive.append(check(row,native,scoped['journal']))
        if d==4:
            assert old['branches'][i]==row
        for field in ('powers','hp','ai','move'):
            changed=deepcopy(row)
            changed['after'][field]={'powers':{},'hp':-42,'ai':[0,0,0],'move':'THE_GUARDIAN_ROLL_ATTACK'}[field]
            try:check(changed,native,scoped['journal'])
            except AssertionError:rejected.append([d,field])
            else:raise AssertionError(('Corruption accepted',d,field))
    try:check(old['branches'][0],reader.read_packed(HERE/'RETAIL_plus0.json.gz'),scoped['journal'])
    except AssertionError:pass
    else:raise AssertionError('Former bug was accepted')
    terminal,=replay['terminal_pairs']; assert terminal['model']==terminal['native']
    corpse=louse_audit.verify()
    residual=replay['unbound_or_different']
    assert [(x['index'],x['phase']) for x in residual]==[(106,'after'),(107,'before'),(307,'after')]
    assert all(x['kind']=='uncertain_corpse_powers' for x in residual[:2]) and corpse['raw_journal']==scoped['journal']
    assert residual[2]['fields']=={'incoming':{'original':[[6,4]],'model':[[6,2]]}}
    assert replay['rows'][-1]['after']==residual[2]['fields']
    report=dict(signature=scoped['signature'],journal=scoped['journal'],replay=files.sha(path),original_inputs=307,
                original_state_count=308,field_group_checks=5837,terminal=terminal,controls=positive,
                reverted_original_bug_rejected=True,rejected_corruptions=rejected,
                raw_remaining=residual,louse_witness=files.sha(HERE/'LOUSE.json'),wire_converter=reader.converter(),
                remaining_unexplained_differences=0)
    files.write(HERE/'AUDIT.json',report)
    print(scoped['signature'],positive,flush=True)


if __name__=='__main__':
    run()
