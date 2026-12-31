from experiments.sa_calibration_round7.after_pickup import original,sources,verify
from experiments.sa_calibration_round7.after_pickup.grids import verify as grid

def record(seed):
    return next(row for row in sources.records() if row['seed']==seed)

def test_original_has_separate_all_escape_and_recovered_gold_paths():
    assert original.run()['dream_catcher_no_pickup_effect']

def test_escape_keeps_card_bundle_without_returning_money():
    r=verify.exercise(record(4040746387462698126))
    assert r['combatants']==[dict(id='LOOTER',hp=15,escaping=True,targetable=False)]
    assert set(r['initial'])=={'bundle','leave'}

def test_independent_gold_purses_and_bottled_power():
    recovered=verify.exercise(record(7320606567230668575))
    assert recovered['initial']['returned'][1][1]==40 and recovered['initial']['gold'][1][1]==12
    power=verify.exercise(record(5186900250428908628))
    assert len(power['bottled'])==1

def test_physical_shrine_transform_and_wing_removal():
    first=grid.branch((record(8323056033720579327),1))
    second=grid.branch((record(8563747669033768009),1))
    assert first['deck_position']==second['deck_position']==2
    assert first['replacement']==grid.transformations([first])[0] and second['charged_hp']==7
