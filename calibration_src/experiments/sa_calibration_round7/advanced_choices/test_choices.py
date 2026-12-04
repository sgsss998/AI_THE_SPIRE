from experiments.sa_calibration_round7.advanced_choices import neow_verify,verify
from experiments.sa_calibration_round6.reference import sha

def test_three_original_openings_bind_selected_cards_by_uuid_and_leave():
    cases=neow_verify.evidence()
    assert len(cases)==3
    for grid,last in cases:
        assert len(set(grid['instances']))==12 and last['legal']==[110]

def test_all_ordered_pairs_in_a_fresh_development_game():
    result=neow_verify.job(neow_verify.records()[0])
    assert len(set((r['first'],r['second']) for r in result['pairs']))==132

def test_old_coin_and_key_are_mutually_exclusive_and_coin_credits_money():
    case=next(r for r in verify.cases() if r[0]==3326754625416354828)
    r=verify.run(case)
    coin=next(x for x in r['branches'] if x['source'] and x['source'][0]==2)
    key=next(x for x in r['branches'] if x['source'] and x['source'][0]==5)
    assert coin['gold']-key['gold']==300 and len(coin['relics'])==len(key['relics'])+1

def test_brew_and_reward_remain_independent():
    case=next(r for r in verify.cases() if r[0]==553508344873021236)
    r=verify.run(case)
    brewed=next(x for x in r['branches'] if x['action']==70)
    assert brewed['belt'][:2]==(17,24) and brewed['after']=='COMBAT_REWARD'
