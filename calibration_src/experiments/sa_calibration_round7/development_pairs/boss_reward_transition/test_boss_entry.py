from pathlib import Path
from experiments.reward_ui_adapter.adapter import Unsupported
from experiments.sa_calibration_round7.development_pairs.boss_reward_transition import repro,edition,wide,session
from experiments.sa_calibration_round7 import campaign

def read(file):return campaign.read(repro.HERE/file)

def test_exact_full_route_at_both_observation_widths():
    narrow,full=read('ROUTE-narrow.json'),read('ROUTE-wide.json')
    assert narrow['inputs']==full['inputs'] and len(full['inputs'])==698
    for r,rt,width in ((narrow,edition,3445),(full,wide,3446)):
        assert r['signature']==rt.interface_signature().state_sha256
        assert r['input_dimensions']==[width,224] and r['full_old_prefix']==566
        assert r['after']['repeat'] and (r['after']['reason'],r['after']['floor'])==('loss',42)
        assert r['after']['first_partial']['step']==228

def test_original_and_independent_room_clone_agree_for_all_twenty_conditions():
    real={r['case']:r for r in read('ORIGINAL.json')['cases']}
    samples=read('VARIANTS.json')['directed_clone_cases']
    assert len(real)==len(samples)==20
    for r in samples:
        original=real[r['case']]
        assert r['settled_assets']==[original['after_hp'],71,original['after_gold']]
        assert r['keys']==original['keys'] and r['legal']==[81,82,83,84]
        assert r['physical_flags_before']==r['physical_flags_after']
    assert (real['active_bloody']['after_hp'],real['capped_bloody']['after_hp'],real['no_heal']['after_hp'])==(40,71,35)
    assert real['ecto_bloody']['after_gold']==139 and real['active']['after_gold']==151

def test_all_three_chest_relics_can_be_claimed_and_the_skip_is_a_true_skip():
    rows=read('CHOICES.json')['cases']
    assert len(rows)==5
    openers={tuple(r['inputs']):r for r in rows}
    for r in rows:
        assert r['shelf']==['EMPTY_CAGE','SLAVERS_COLLAR','BUSTED_CROWN']
        assert r['keys_before']==r['keys_after']==[1,0,0]
        if r['picker']:assert r['picker']['legal']==[110,111,112,177]
    before=openers[(171,)];assert before['relics_before']==before['relics_after']
    empty=openers[(110,110)]['empty_cage'];assert empty['before_size']-empty['after_size']==2
    pending=read('UNCLAIMED.json')
    assert any(any(row[0]==4 for row in r['reward_rows']) for r in pending)
    assert all(r['new_gold']==r['old_gold']+12 for r in pending)

def test_live_stale_token_and_forged_gold_keys_or_deck_do_not_pass():
    j,a=repro.inputs();e,s,f=repro.replay(edition,j,a)
    env=e._source._env;owner=e._inner.delegate._reward;old=owner.p.base;count=env.steps
    try:
        owner.step(171,token='different-bound-frame')
    except Unsupported:pass
    else:raise AssertionError('Expired reward was accepted')
    assert env.steps==count and env.floor==33
    trial=env.clone();assert trial.step(81)
    actual=tuple(trial.observe());flags=session.relic_switches().read(env,count);end=session.relic_switches().read(trial,trial.steps)
    assert session.expected(old,actual,flags,end)
    for k in (0,2,14,32,707):
        forged=list(actual);forged[k]+=1
        assert not session.expected(old,tuple(forged),flags,end)
    moved=repro.step(s,f,171)
    assert moved.page=='BOSS_CHEST_ROOM' and repro.legal(moved)==[110,171]
