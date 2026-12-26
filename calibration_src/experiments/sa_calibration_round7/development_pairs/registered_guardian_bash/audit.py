"""Reconstruct the reported discrepancy from original attack frames, random words and remaining HP."""
from copy import deepcopy
from hashlib import sha256
from .original import HERE, prior, fixture
from ..registered_looter_terminal import audit as reader
from ..registered_rewards_and_guardian import edition

files=prior.campaign.files
def check(row,native,journal):
    d=row['delta']
    assert native['control_hp']==d and d in (0,4) and native['executed']==257
    assert native['journal']==journal and native['source']==reader.RETAIL and native['status']=='settled'
    assert native['fixture_sources']['Guardian.java']==sha256(fixture().encode()).hexdigest()
    fixed=deepcopy(native['before']);g=fixed['game_state']
    g['current_hp']+=d;g['combat_state']['player']['current_hp']+=d
    assert fixed==native['fixed']
    start,end=native['phases'][0],native['phases'][-1]
    old,new=row['before'],row['after'];screen=native['after']['game_state'];enemy,=screen['combat_state']['monsters']
    assert start['hp']==old['hp']+d==13+d and start['block']==old['block']==20
    assert start['intent']=='ATTACK' and start['damage']==36 and start['move']==2
    assert old['move']=='THE_GUARDIAN_FIERCE_BASH' and row['initial_monster'][7:10]==[1,36,1]
    assert start['powers']==old['powers']=={'Vulnerable':92,'Mode Shift':11}
    assert new['powers']==end['powers']=={x['id']:x['amount'] for x in enemy['powers']}
    assert new['move']=='THE_GUARDIAN_VENT_STEAM' and new['last']=='THE_GUARDIAN_FIERCE_BASH'
    assert (enemy['move_id'],enemy['last_move_id'],enemy['move_base_damage'],enemy['move_adjusted_damage'],enemy['move_hits'])==(7,2,-1,-1,1)
    assert new['hp']==end['hp']==row['observed_hp']==screen['current_hp']==(1 if d else 0)
    assert row['done']==(d==0) and row['observed_hp']==max(0,13+d+20-36)
    for k in ('block','enemy_hp','enemy_block','gold'):
        assert end[k]==new[k] and start[k]==old[k]
    assert new['enemy_hp']==119 and new['gold']==70 and new['block']==0
    assert all(list(map(int,p['ai']))==new['ai']==old['ai'] for p in native['phases'])
    assert any(p['current']=='DamageAction' and p['move']==2 and p['damage']==36 for p in native['phases'])
    if d:
        assert 170 in row['legal'] and screen['screen_type']=='NONE'
        assert row['final_monster'][7:10]==[7,0,0] and new['powers']['Vulnerable']==91
        assert enemy['intent']==end['intent'] and end['move']==7 and enemy['intent'] in ('DEBUFF','STRONG_DEBUFF')
    else:
        assert not row['legal'] and screen['screen_type']=='GAME_OVER'
        assert row['final_monster'][7:10]==[1,36,1] and new['powers']['Vulnerable']==92
        assert end['move']==2 and enemy['intent']==end['intent']=='ATTACK' and end['damage']==36
    return dict(added_hp=d,physical_hp=new['hp'],original_hp=end['hp'],original_shown=end['intent'],
        original_shown_damage=end['damage'],wire_damage=enemy['move_adjusted_damage'],original_next_move=enemy['move_id'],
        model_next_move=new['move'],original_powers=end['powers'],public_intent=row['final_monster'][7:10],ai=new['ai'],
        run_changes=len(native['phases']))

def run():
    path=HERE.parent/'registered_rewards_and_guardian/originals/15.json.gz'
    pair=reader.read_packed(path);model=files.read(HERE/'MODEL.json')
    assert model['replay']==files.sha(path) and model['signature']==pair['signature']['state_sha256']==edition.interface_signature().state_sha256
    assert pair['checked_original_inputs']==pair['original_inputs']==258 and pair['naturally_replayed']
    assert pair['field_group_checks']==4747 and pair['distinct_checked_native_states']==259 and model['journal']==pair['journal_sha256']
    terminal,=pair['terminal_pairs'];assert terminal['native']==terminal['model']
    raw,=pair['unbound_or_different']
    assert (raw['index'],raw['phase'],raw['fields'])==(258,'after',{'incoming':{'original':[[-1,1]],'model':[[36,1]]}})
    checks=[];mutations=[]
    for row in model['branches']:
        d=row['delta'];file=HERE/f'RETAIL_plus{d}.json.gz';native=reader.read_packed(file)
        checks.append(dict(source=files.sha(file),**check(row,native,model['journal'])))
        for k,v in [('hp',-3),('ai',[]),('powers',{}),('move','NONE')]:
            wrong=deepcopy(row);wrong['after'][k]=v
            try:check(wrong,native,model['journal'])
            except AssertionError:mutations.append([d,k])
            else:raise AssertionError(('accepted altered field',d,k))
    files.write(HERE/'AUDIT.json',dict(signature=model['signature'],journal=model['journal'],replay=model['replay'],
        original_inputs=258,states=259,checked_fields=4747,terminal=terminal,raw=raw,controls=checks,
        converter=reader.converter(),rejected=mutations,unexplained=0))
    print(checks,flush=True)
if __name__=='__main__':run()
