import json
from copy import deepcopy
from types import SimpleNamespace
from experiments.sa_calibration_round7.selection_inventory.smoke_clock import kernel,native,session
def test_native_empty_reward_requires_consumed_potion_and_no_intervening_input():
    r=json.loads((kernel.HERE/'ORIGINAL_CLOCK_WITH_NATIVE.json').read_text());a,b,c,d=[v['raw'] for v in r['potion']]
    bits=[False]*224;bits[223]=True
    v=[0]*3430;v[3]=3;v[7]=1;v[-1]=147
    f=SimpleNamespace(action_version='x'+session.TAG,supported_actions=tuple(bits),state=SimpleNamespace(vector=v),done=False)
    receipt=dict(command='potion use 1',before=a,after=b)
    readings=r['clock_readings'];x=next(x for x in readings if x['command']=='potion use 0' and x['kind']=='after_command')
    clock=dict(before=dict(float_bits=x['float_bits'],is_escaping=True),after=dict(float_bits=0,is_escaping=False))
    ok=native.natural_wait(c,d,f,smoke_receipt=receipt,clock=clock)
    assert ok['original_inputs']==0 and ok['action']==223 and ok['native_ticks_before']==147
    assert native.natural_wait(c,d,f,smoke_receipt=receipt,intervening_commands=['end']) is None
    assert native.natural_wait(c,d,f,smoke_receipt=dict(receipt,command='potion discard 1')) is None
    bad=deepcopy(d);bad['game_state']['screen_state']['rewards']=[{'reward_type':'GOLD'}]
    assert native.natural_wait(c,bad,f,smoke_receipt=receipt) is None
    assert native.natural_wait(c,d,f,smoke_receipt=receipt,clock=dict(before=clock['after'],after=clock['after'])) is None

def test_original_timer_matches_all_151_actual_update_pairs():
    doc=json.loads((kernel.HERE/'ORIGINAL_CLOCK_WITH_NATIVE.json').read_text())
    before=[native.remaining(x['float_bits'],x['escaping']) for x in doc['clock_readings'] if x['kind']=='before_update']
    after=[native.remaining(x['float_bits'],x['escaping']) for x in doc['clock_readings'] if x['kind']=='after_update']
    assert before==list(range(151,0,-1)) and after==list(range(150,-1,-1))
