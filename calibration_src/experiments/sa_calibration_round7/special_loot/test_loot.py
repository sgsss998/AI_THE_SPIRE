import pytest
from experiments.sa_calibration_round7.special_loot import fixed,original,verify
from experiments.sa_calibration_round7.wall.verify import step


def test_second_group_remains_in_original_order_after_choosing_the_first_or_second_bundle():
    for case in fixed.job(2000023):
        cards=[x for x in case['log'] if x['before']=='CARD_REWARD' and x['action']!=177]
        assert len(cards)==2
        assert cards[0]['row'][3]==case['first_bundle']
        for x in cards:
            assert x['assets_after']['deck']==x['assets_before']['deck']+[(x['row'][1],x['row'][2])]


def test_bowl_is_an_alternative_to_this_card_and_gives_two_hp():
    card,bowl=fixed.job(9000035)
    picked=next(x for x in card['log'] if x['row'] and x['row'][0]==1)
    converted=next(x for x in bowl['log'] if x['row'] and x['row'][0]==14)
    assert converted['action']==113
    assert len(picked['assets_after']['deck'])==len(picked['assets_before']['deck'])+1
    a,b=converted['assets_before'],converted['assets_after']
    assert b['deck']==a['deck'] and b['hp']==a['hp']+2 and b['max_hp']==a['max_hp']+2


def test_two_smoke_slots_and_two_extended_room_types():
    for seed in [3000017,4000035]:
        case,=fixed.job(seed)
        row,=case['log']
        assert row['action']==171 and row['assets_after']==row['assets_before']


def test_toxic_egg_upgrades_the_selected_skill():
    case,=fixed.job(3000026)
    chosen=next(x for x in case['log'] if x['row'] and x['row'][0]==1)
    assert chosen['row'][2]==1 and chosen['assets_after']['deck'][-1]==(chosen['row'][1],1)


def test_native_identity_sources_are_independent():
    source=original.evidence()
    assert len(source['verified'])==9
