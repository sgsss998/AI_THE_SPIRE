from experiments.sa_calibration_round7.elite_loot import verify,original


def test_whetstone_two_same_faces_and_changed_order():
    first,last=verify.job(2000016)
    expected=([4,5],[15,18])
    for case,slots in zip((first,last),expected,strict=True):
        row=next(x for x in case['history'] if x['shown'] and x['shown'][0]==2)
        changed=[i for i,(a,b) in enumerate(zip(row['before_deck'],row['after_deck'],strict=True)) if a!=b]
        assert changed==slots
        assert all((row['before_deck'][i][0],1)==row['after_deck'][i] for i in changed)


def test_passive_relic_keeps_hp_gold_deck_and_potion_slots():
    for seed in (1000054,2000061,8000010,17000023):
        case=verify.scenario(seed,True)
        row=case['history'][0]
        assert row['shown'][0]==2
        for label in ('hp_gold','deck','belt'):assert row['before_'+label]==row['after_'+label]
        assert len(row['after_relics'])==len(row['before_relics'])+1


def test_original_order_and_pickup_methods():
    assert len(original.evidence()['passive_pickup_methods'])==4
