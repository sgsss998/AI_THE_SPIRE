from experiments.sa_calibration_round6.reference import read
from experiments.sa_calibration_round7.elite_claims import original,survey,verify,discover,extra_verify

def test_original_upgrade_hooks():
    data=original.run()['real_egg_preview_and_receipt']
    assert data['FrozenEgg2']==['0,0,1','0,0,1'] and data['ToxicEgg2']==['0,1,0','0,1,0']

def test_take_frozen_egg_before_or_after_the_same_power():
    job=next(r for r in discover.additional() if r[1]['seed']==8500724774695141029)
    case=verify.run(job);ends=[]
    for path in case['routes']:
        for line in path:
            if line['kind']=='c0':ends.append(line['last_card'])
    assert [56,0] in [list(x) for x in ends] and [56,1] in [list(x) for x in ends]

def test_lightning_can_target_each_of_three_identical_skills():
    job=next(r for r in survey.records() if r[1]['seed']==6813203758410623883)
    result=extra_verify.run(job);selected={step['bottled'][2] for run in result['routes'] for step in run if step['page']=='ELITE_BOTTLE_SKILL'}
    assert {6,7,8}<=selected
