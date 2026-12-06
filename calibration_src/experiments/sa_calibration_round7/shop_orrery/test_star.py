from experiments.sa_calibration_round6.reference import read
from experiments.sa_calibration_round7.shop_orrery import verify

def test_origin_proves_all_card_names_and_return_destination():
    raw=read(verify.HERE/'ORIGINAL.json')
    assert raw['return_receipt']=='RETURN\tNONE\tfalse\ttrue' and raw['matches'] and raw['matching_rng']
    assert raw['original_rng'][2]==45 and len(raw['original'])==5 and all(len(x)==3 for x in raw['original'])

def test_fifth_group_then_first_group_and_back_to_same_shop():
    r=verify.branch([(4,2),(0,1)])
    assert r['gold_after_second_purchase']==3 and len(r['claimed'])==2 and r['remaining_groups']==3

def test_each_first_pick_was_executed_and_all_original_shop_warnings_cleared():
    cases=read(verify.HERE/'TRANSACTIONS.json')['branches']
    assert len(cases)==19 and len([c for c in cases if len(c['claimed'])==1])==15
    assert len([c for c in cases if len(c['claimed'])==5])==2
    records=read(verify.HERE.parent/'shop_range/ORRERY.json')
    assert len(records)==63 and sum(len(r['cases']) for r in records)==676
    assert not any(c['gaps'] for r in records for c in r['cases'])
