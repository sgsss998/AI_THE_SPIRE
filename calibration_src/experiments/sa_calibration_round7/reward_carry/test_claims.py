from experiments.sa_calibration_round7.reward_carry import original,tornado_verify,green_verify
from experiments.sa_calibration_round7.elite_claims import discover

def test_cursed_key_draw_is_one_original_card_rng_call():
    data=original.run()
    assert data['native_result'][0]==data['simulator_result']=='Parasite' and data['end'][2]==data['start'][2]+1

def test_bottle_or_blue_key_and_discard_on_modal():
    result=tornado_verify.run()
    assert all(step['complete'] for path in result['routes'] for step in path)

def test_ectoplasm_drops_do_not_forfeit_the_unlinked_green_key():
    job=next(r for r in discover.additional() if r[1]['seed']==6197233662533488356)
    data=green_verify.run(job);paths=data['routes']
    assert [p[-1]['green_key'] for p in paths]==[1,1,1,0] and len({p[-1]['gold'] for p in paths})==1
