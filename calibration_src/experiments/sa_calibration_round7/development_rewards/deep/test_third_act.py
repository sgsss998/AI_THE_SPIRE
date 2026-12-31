import json
from experiments.sa_calibration_round7.development_rewards.deep.original import evidence
from experiments.sa_calibration_round7.development_rewards.deep.verify import HERE, branch

def test_original_event_and_chest_hooks():
    assert evidence()==json.loads((HERE/'RETAIL.json').read_text())
def test_memories_and_sapphire_are_playable():
    groups=branch((2,[112,110,111,110,110,110,171]))
    chest=branch((None,[111,171]))
    assert groups['actions'][-1]['deck_size']==31 and chest['actions'][-1]['key']==1
