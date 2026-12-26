"""Independently compare the indicator bound to the current attack with the command API's next move."""
from copy import deepcopy
from hashlib import sha256
from ..registered_looter_terminal import audit as reader
from .native import HERE,guardian_source

def check(row,obs,journal):
    d=row['delta']
    assert d in (0,6) and obs['status']=='settled' and obs['control_hp']==d and obs['executed']==264
    assert obs['source']==reader.RETAIL and obs['journal']==journal
    assert obs['fixture_sources']['Guardian.java']==sha256(guardian_source().encode()).hexdigest()
    fixed=deepcopy(obs['before']);g=fixed['game_state'];g['current_hp']+=d;g['combat_state']['player']['current_hp']+=d
    assert obs['fixed']==fixed
    phases=obs['phases'];start,exit=phases[0],phases[-1]
    before,after=row['before'],row['after'];game=obs['after']['game_state'];enemy,=game['combat_state']['monsters']
    assert start['hp']==before['hp']+d==7+d and start['block']==before['block']==24 and start['damage']==36
    assert start['intent']=='ATTACK' and start['move']==2
    assert before['move']=='THE_GUARDIAN_FIERCE_BASH' and row['initial_monster'][7:10]==[1,36,1]
    assert start['powers']==before['powers']=={'Mode Shift':13}
    assert after['powers']==exit['powers']=={p['id']:p['amount'] for p in enemy['powers']}
    assert after['move']=='THE_GUARDIAN_VENT_STEAM' and after['last']=='THE_GUARDIAN_FIERCE_BASH'
    assert (enemy['move_id'],enemy['last_move_id'],enemy['move_base_damage'],enemy['move_adjusted_damage'],enemy['move_hits'])==(7,2,-1,-1,1)
    assert after['hp']==exit['hp']==row['observed_hp']==game['current_hp']==max(0,7+d+24-36)
    for k in ('block','enemy_hp','enemy_block','gold'):
        assert start[k]==before[k] and exit[k]==after[k]
    assert after['enemy_hp']==133 and after['gold']==120 and after['block']==0
    assert all(list(map(int,z['ai']))==after['ai']==before['ai'] for z in phases)
    assert any(z['current']=='DamageAction' and z['move']==2 and z['damage']==36 for z in phases)
    if d:
        assert not row['done'] and 170 in row['legal'] and game['screen_type']=='NONE'
        assert row['final_monster'][7:10]==[7,0,0] and enemy['intent']==exit['intent']=='STRONG_DEBUFF' and exit['move']==7
    else:
        assert row['done'] and not row['legal'] and game['screen_type']=='GAME_OVER'
        assert row['final_monster'][7:10]==[1,36,1] and exit['intent']==enemy['intent']=='ATTACK' and exit['move']==2 and exit['damage']==36
    return dict(delta=d,hp=after['hp'],current_intent=exit['intent'],physical_damage=exit['damage'],
                wire_next_move_damage=enemy['move_adjusted_damage'],model_next=after['move'],ai=after['ai'],frames=len(phases))
