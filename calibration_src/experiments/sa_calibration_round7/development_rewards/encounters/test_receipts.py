import json
from experiments.sa_calibration_round7.development_rewards.encounters.original import evidence,HERE
from experiments.sa_calibration_round7.development_rewards.encounters.verify import cases,route

def test_original_room_and_chest_rules():
    assert evidence()==json.loads((HERE/'RETAIL.json').read_text())

def test_boss_purse_and_independent_chest_item():
    wanted={2185838190025345468,6624678638101440469}
    routes=[route((family,r,'reverse')) for family,r in cases() if r['seed'] in wanted]
    assert len(routes)==2 and all(r['open'] for r in routes)
    third=next(r for r in routes if r['seed']==6624678638101440469)
    assert any(s['option']=='key' for s in third['steps']) and any(s['option'].startswith('relic') for s in third['steps'])
