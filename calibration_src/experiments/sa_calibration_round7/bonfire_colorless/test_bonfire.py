from experiments.sa_calibration_round6.reference import read
from experiments.sa_calibration_round7.bonfire_colorless.verify import HERE,check
from experiments.sa_calibration_round7.bonfire_colorless.controls import fixture

def test_precise_natural_blind_occurrence_and_reward():
    row=check(12)
    original=read(HERE/'ORIGINAL.json')['cases'][12]
    assert (row['card'],row['deck_position'],list(row['hp']))==(original['confirmed_card'],original['confirmed_position'],original['after_hp'])

def test_registered_native_rarities_and_physical_results():
    native=read(HERE/'ORIGINAL.json')['cases']
    for row in native[13:-1]:
        for upgraded in (0,1):
            assert list(fixture(row['confirmed_card'],upgraded))==row['after_hp']
    assert native[-1]['offered_positions']==[3]
