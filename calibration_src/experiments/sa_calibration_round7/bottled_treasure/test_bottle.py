from experiments.sa_calibration_round7.bottled_treasure import verify

def test_three_original_relic_types_use_the_selected_card_object():
    assert len(verify.original()['steps'])==3

def test_choose_specific_defend_and_forfeit_sapphire():
    r=verify.check(3)
    assert r['targets']==[dict(option=3,permanent_position=9,name='Defend_G',upgrade=0,discarded=False,map=True)]
