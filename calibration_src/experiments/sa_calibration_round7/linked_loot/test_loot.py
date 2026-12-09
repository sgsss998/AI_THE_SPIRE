from experiments.sa_calibration_round7.linked_loot import chest_verify as ch,purse_verify as pv


def test_same_face_bottle_choices_bind_two_different_strikes():
    test=[ch.branch(3000050,'relic',i) for i in (4,5)]
    a,b=[r['log'][1] for r in test]
    assert a['row'][:3]==b['row'][:3] and a['bottled'][1:]==(6,0,0) and b['bottled'][1:]==(5,0,0)


def test_linked_blue_key_and_two_more_potion_slots_are_exclusive():
    relic,key,_=ch.job(1000062)
    r=next(x for x in relic['log'] if x['row'] and x['row'][0]==2)
    k=next(x for x in key['log'] if x['row'] and x['row'][0]==5)
    assert r['old_belt'][0]==k['old_belt'][0]==k['new_belt'][0]==2 and r['new_belt'][0]==4
    assert k['keys']==[0,1] and r['keys']==[0,0]


def test_two_wallet_claim_orders():
    first,second=pv.job(31)
    for case in (first,second):
        g=case['history'][:2]
        assert all(q['new_gold']-q['old_gold']==q['row'][1] for q in g)
        assert sorted(q['row'][1] for q in g)==[13,60]
        assert [int(q['row'][2]) for q in g]==([0,1] if case['regular_first'] else [1,0])
