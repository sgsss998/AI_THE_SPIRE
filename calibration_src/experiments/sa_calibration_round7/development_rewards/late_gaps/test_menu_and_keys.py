import json
from experiments.sa_calibration_round7.development_rewards.late_gaps.original import evidence,HERE
from experiments.sa_calibration_round7.development_rewards.late_gaps.keys_verify import run,GREEN,WHEEL

def test_retail():
    assert evidence()==json.loads((HERE/'RETAIL.json').read_text())
def test_keys_and_two_card_groups():
    assert run((GREEN,['relic53','key']))['steps'][-1]['keys']==(0,1,0)
    assert run((WHEEL,['potion','show1','card1','show0','card0']))['steps'][-1]['keys']==(0,1,1)
