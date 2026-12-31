from experiments.sa_calibration_round6.reference import read
from experiments.sa_calibration_round7.later_combat_rewards import original,survey,verify

def test_retail_claim_hooks_and_fourth_card():
    result=original.run();assert result['active']==read(survey.HERE/'ORIGINAL.json')['active']
    assert result['active']['QUESTION_CARD']==['changeNumberOfCardsInReward']

def test_four_card_purse_has_distinct_gold_and_all_four_cards():
    case=next(r for r in survey.records() if r['seed']==7897415831262280877);v=verify.branch(case)
    assert len(v['card_panel'])==4
    assert v['native_rows']['returned'][1][1]==40 and v['native_rows']['gold'][1][1]==12
