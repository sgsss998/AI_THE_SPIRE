from experiments.sa_calibration_round7.development_rewards.late_gaps.additional_cases import WOMAN,ELITE,run
from experiments.sa_calibration_round7.development_rewards.late_gaps.wheel_verify import run as wheel
def test_power_instance_and_act_two_potion_seller():
    first=run((ELITE,['bottle',110,'leave']))['path'][1]['bottle'][3]
    second=run((ELITE,['bottle',111,'leave']))['path'][1]['bottle'][3]
    assert first and second and first!=second
    assert run((WOMAN,[111,110,'leave']))['path'][-1]['after'][17:19]==(36,20)
def test_three_keys_and_pandora_boss():
    out=wheel(('after-f16-140.json',['returned','potion','gold','show1','card0','show0','card2']))
    assert out['steps'][-1]['keys']==(1,1,1) and out['steps'][-1]['wallet']==169
    other=wheel(('after-f8-145.json',['gold','potion','show0','card0']))
    assert other['steps'][-1]['page']=='BOSS_CHEST_ROOM'
