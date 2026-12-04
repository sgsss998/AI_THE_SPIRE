from dataclasses import replace
import pytest
from experiments.sa_calibration_round2.boss.verify_opening import CASES
from experiments.sa_calibration_round6.reference import read
from experiments.sa_calibration_round7.combat_rewards import boss_verify,deep_candidate,split_boss


@pytest.mark.parametrize('discard',(105,106))
def test_ambush_keeps_discard_but_waits_to_offer_combat_use(discard):
    r=boss_verify.run(CASES[1],discard_test=discard)
    assert r['actions']==[105,106,110]
    assert r['native_confirm']==[('DuplicationPotion',False,True),('LiquidBronze',False,True)]
    assert r['native_battle']==[('DuplicationPotion',True,True),('LiquidBronze',True,True)]
    want=list(r['before']);want[discard-105]=0
    assert r['after_discard']==r['confirmed']==want


def test_real_split_replays_both_physical_children_through_death():
    r=boss_verify.run(CASES[1])
    assert r['steps']==244 and len(r['bridges'])==4 and r['boss_inputs']==36
    assert r['stop'] is None and r['terminal']['differences']=={}
    assert r['terminal']['original_hp']==r['terminal']['sim_hp']==0
    assert r['terminal']['original_gold']==r['terminal']['sim_gold']==204
    assert not r['terminal']['original_victory'] and not r['terminal']['sim_victory'] and r['terminal']['game_over']
    assert 'enemies' not in r['detailed_difference_counts']
    acts=[q for q in r['inputs'] if q['sequence']>=638]
    assert any(q['command'].endswith(' 0') and q['command'].startswith('play') for q in acts)
    assert any(q['command'].endswith(' 2') and q['command'].startswith('play') for q in acts)
    assert any(q['command']=='confirm' for q in acts)


def test_split_must_have_a_real_living_parent_with_matching_children():
    route=read(boss_verify.HERE/'BOSS_ROUTE.json')
    session=deep_candidate.make_session();f=session.reset(route['seed'])
    for q in route['inputs']:
        if q['sequence']==637:break
        f=boss_verify.step(session,f,q['action'])
    after=boss_verify.step(session,f,170)
    # Production preserves the name only in the policy projection. Compare the underlying child packet.
    raw=session.engine._source._current
    frame=replace(after,state=replace(after.state,vector=raw.raw_base))
    assert split_boss.split_receipt(f,frame,None,170)
    assert split_boss.split_receipt(f,frame,None,0) is None
    for column,offset,value in [(0,2,99),(1,0,split_boss.PARENT),(2,0,split_boss.CHILDREN[0])]:
        vec=list(raw.raw_base);vec[993+column*52+offset]=value
        assert split_boss.split_receipt(f,replace(frame,state=replace(frame.state,vector=tuple(vec))),None,170) is None
