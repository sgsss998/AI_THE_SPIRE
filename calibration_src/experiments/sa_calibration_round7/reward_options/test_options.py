from experiments.sa_calibration_round7.reward_options import original,neow_verify,legacy_verify,gift_verify,verify

def test_original_neow_full_belt_includes_drink_discard_and_reward_click():
    frame=original.run()['exact_menu'][-1]
    assert set(frame['checked'])=={70,105,106,110,171}

def test_opening_discard_frees_the_chosen_slot_and_can_take_all_three():
    result=neow_verify.job(next(neow_verify.games()))
    assert len(result['branch_routes'])==12
    assert any(105 in r['restored'] for r in result['archived'])

def test_old_treasure_whetstone_upgrades_specific_attacks():
    job=next(r for r in legacy_verify.cases() if r[0]==7701612588646641355)
    r=legacy_verify.run(job)
    assert any(len(b['upgrades'])==2 for b in r['branches'])

def test_house_drop_after_claim_returns_to_same_screen():
    job=next(r for r in gift_verify.cases() if r[0]==7488643973801867784 and any(r[2]['belt']))
    assert 105 in gift_verify.run(job)['verified']

def test_known_elite_full_menu_shows_actual_card_identifiers():
    job=next(r for r in verify.cases() if r[2]['page']=='CARD_REWARD')
    r=verify.run(job)
    assert 177 in r['verified'] and len(r['branches'])>=4
