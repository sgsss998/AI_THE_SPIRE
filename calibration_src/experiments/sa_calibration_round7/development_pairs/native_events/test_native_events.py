"""Stable regressions for a real room choice and its alternate, independently replayed outcomes."""
from experiments.sa_calibration_round7.development_pairs.native_events import original_rules, verify


def test_python_adapter_was_checked_against_the_same_recording():
    r=verify.campaign.read(verify.HERE/'BRANCHES.json')
    assert r['adapter_sha256']==verify.campaign.sha(verify.HERE/'session.py')
    assert r['journal_sha256']==verify.campaign.sha(verify.JOURNAL)
    assert r['original_inputs']==211
    frames={s['before_command']:s['state'] for s in r['original']}
    assert frames[93]['screen']=='REST' and 'proceed' in frames[93]['commands']
    assert frames[96]['choices']==['leave'] and frames[98]['choices']==['continue']
    assert frames[100]['choices']==['leave']
    assert all(v['potions'][0]['drink'] and v['potions'][0]['drop'] for v in frames.values())


def test_all_visible_material_actions_were_executed():
    result=verify.campaign.read(verify.HERE/'BRANCHES.json')
    for stage,proceed in verify.PHASES.values():
        frame=[b for b in result['interlude_actions'] if b['stage']==stage]
        assert {r['action'] for r in frame}=={70,105,proceed}
        for item in frame:
            original,actual=item['before'],item['after']
            if item['action']==proceed:
                assert original==actual
            elif item['action']==105:
                assert actual['belt']==[0,0] and actual['rng']==original['rng']
            else:
                assert actual['belt']==[18,10] and actual['rng'][0][2]-original['rng'][0][2]==8
    choices={b['action']:b for b in result['face_choices']}
    assert list(choices)==[110,111,112]
    assert choices[110]['after']['hp']==60 and choices[110]['after']['gold']==85
    assert choices[111]['after']['relics'][-1]=='SSSERPENT_HEAD'
    assert choices[112]['before']==choices[112]['after']


def test_every_ordinary_rest_result_and_ooze_success_stays_until_proceed():
    cases=verify.campaign.read(verify.HERE/'BRANCHES.json')['alternate_room_choices']
    by={r['branch']:r for r in cases}
    assert by['rest']['after']['hp']==66 and by['rest']['actions'][-1]['page']=='REST_PROCEED'
    assert by['recall']['after']['keys']==[1,0,0] and by['recall']['actions'][-1]['page']=='REST_PROCEED'
    assert by['smith']['after']['deck_sha256']!=by['smith']['before']['deck_sha256']
    assert by['smith']['actions'][-1]['page']=='PERMANENT_CARD_LEAVE'
    assert by['reach_twice']['after']['hp']==55 and by['reach_twice']['after']['relics'][-1]=='THE_BOOT'


def test_original_trade_shuffle_and_belt_eligibility():
    rules=verify.campaign.read(verify.HERE/'RULES.json')
    assert rules['retail_executable_sha256']==original_rules.RETAIL
    assert set(rules['methods'])==set(original_rules.METHODS)
    values=rules['observations']
    assert all(r[-2:]==['true','true'] for r in values[:3])
    assert [(r[1],r[2],r[-1]) for r in values[3:]]==[('0','SsserpentHead','1'),('1','GremlinMask','1'),('5','Circlet','1')]
