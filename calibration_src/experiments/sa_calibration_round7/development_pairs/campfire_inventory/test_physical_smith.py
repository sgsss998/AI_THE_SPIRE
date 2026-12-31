"""Re-run the known discarded and drinkable bottle counterexamples through the ordinary public API."""
from pathlib import Path
from experiments.sa_calibration_round7 import campaign
from experiments.sa_calibration_round7.development_pairs.campfire_inventory import compare,fruitback

ROOT=Path(__file__).parent
def test_later_physical_duplicate_is_upgraded_after_cancel_and_discard():
    row=compare.check_one(1091)
    assert row['states']==9 and row['actions']==8 and row['position']==3
    original=campaign.read(ROOT/'RETAIL_1091_discard.json')['rows']
    assert original[3]['chosen_position']!=original[5]['chosen_position']
    assert original[-1]['belt'][0][0]=='Potion Slot'

def test_consumed_fruit_remains_consumed_after_return_to_fire():
    src=ROOT/'FRUIT_BACK_BASELINE.json'
    assert campaign.read(src)['error']['kind']=='ValueError'
    rows,error=fruitback.run('experiments.sa_calibration_round7.campfire_event_and_nightmare','FRUIT_BACK_INTEGRATED.json')
    assert error is None and len(rows)==9 and all(r['complete'] for r in rows)
    assert rows[1]['health']==[24,66] and 70 in rows[1]['actions']
    assert all(r['health']==[29,71] and r['belt'][0]==0 and 70 not in r['actions'] for r in rows[2:])
