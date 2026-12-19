from experiments.sa_calibration_round6.reference import read
from experiments.sa_calibration_round7.bonfire_colorless.purity_empty.verify import HERE,checked

def test_retail_with_zero_one_and_four_cards():
    cases=read(HERE/'ORIGINAL.json')['cases']
    assert len(cases)==6
    assert all(x['finished']==(x['hand']==0) for x in cases)
    assert all(x['hand_visible']==x['can_pick_zero']==x['any_number']==(x['hand']>0) for x in cases)

def test_development_game_reaches_a_natural_end():
    r=checked()
    assert r==read(HERE/'RESULT.json') and r['end']['hp']==0
