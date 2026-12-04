from experiments.sa_calibration_round7.development_pairs.discard_shuffle_witness import trigger,capture,session
from types import SimpleNamespace
import json

def test_real_shuffle_uses_recorded_stream_and_original_physical_order():
    case=trigger.campaign.read(trigger.HERE/'OUT-1073.json')
    assert case['corrected']['reason']=='loss' and case['corrected']['repeat']
    assert json.loads(json.dumps(capture.capture(case)))==trigger.campaign.read(trigger.HERE/'RNG-1073.json')

def test_absent_or_stale_before_state_does_not_unlock_the_interface():
    point=trigger.campaign.read(trigger.HERE/'RNG-1073.json')['observations'][0]
    before=SimpleNamespace();moved=SimpleNamespace()
    args=(None,before,None,None,point['prior_cards'],point['resulting_cards'],point['action'],None,None)
    assert session.requires_shuffle(before,point['action'],point['prior_cards'])
    assert session.verified_start(*args,previous=None) is False
    assert session.verified_start(*args,previous=(moved,point['before_words'])) is False
    assert session.verified_start(*args,previous=(before,None)) is False

def test_original_cardgroup_shuffle_agrees_with_dealt_physical_cards():
    game=trigger.campaign.read(trigger.HERE/'ORIGINAL.json')['cases'][0]
    assert game['seed']==2802824269004427959
    assert (game['input_number'],game['drawn_old_pile'],game['drawn_shuffled'])==(123,1,2)
    assert game['retail_permutation']==[0,7,8,5,2,3,4,6,1]
    assert game['after_words'][2]==game['before_words'][2]+1
