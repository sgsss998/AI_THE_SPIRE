import json
from experiments.sa_calibration_round7.development_rewards.extra.original import evidence
from experiments.sa_calibration_round7.development_rewards.extra.verify import HERE,FIGHT,HOUSE,route

def test_game_rules():
    assert evidence()==json.loads((HERE/'RETAIL.json').read_text())
def test_mushroom_and_house():
    assert route((FIGHT,['potion','show','card2','leave']))['path'][-1]['wallet']==57
    assert route((HOUSE,['potion','gold','show','card1','leave']))['path'][-1]['hp']==(65,78)
