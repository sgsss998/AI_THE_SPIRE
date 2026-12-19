from experiments.sa_calibration_round7.v32_settlement import retail,verify,session
from experiments.sa_calibration_round6.reference import read

def test_official_no_reward_hook_and_literal_initial_counts():
    assert retail.generate()==read(retail.HERE/'ORIGINAL.json')
    assert session.COUNTER[session.event.relic_id('OMAMORI')]==3
    assert session.event.relic_id('WHETSTONE') not in session.COUNTER

def test_fairy_prevents_lethal_event_and_seeded_pair_is_upgraded():
    case=next(r for r in verify.inputs() if r[1]['seed']==2000049)
    actual=verify.run(case)
    assert actual['original_java_upgrades']==[4,5] and actual['map']

def test_blue_key_shares_a_real_charm_and_gold_is_independent():
    case=next(r for r in verify.inputs() if r[1]['seed']==3535945554764495046)
    assert len(verify.run(case)['routes'])==9
