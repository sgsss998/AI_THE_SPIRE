"""Compare the three recorded original choices while the escape timer counts down."""
from .session import HERE
from ...campaign import write
import json

def run():
    get=lambda name:json.loads((HERE/name).read_text())
    wait=get('NATIVE_FRUIT_SMOKE.json');quick=get('NATIVE_SMOKE_CONFIRM.json');fruit=get('NATIVE_FRUIT_DURING_ESCAPE.json')
    for doc in (wait,quick,fruit):
        assert doc['seed']==15 and doc['fixture'] and len(doc['steps'])==60 and doc['status']=='settled'
        assert doc['potion'][-1]['state']['screen']=='COMBAT_REWARD' and not doc['potion'][-1]['state']['choices']
    assert wait['auto_left'] and quick['fast_confirm_sent']
    left,right=(d['potion'][2]['state'] for d in (wait,quick))
    variation={k:[left[k],right[k]] for k in left if left[k]!=right[k]}
    assert set(variation)<={'choices'} and left['selected']==right['selected']
    raw=quick['potion'][2];old=raw['physical_selected'][0][0];seen=next(q for q in quick['potion'][3:] if q['state']['screen']=='NONE')
    assert old in seen['discard_uuids']
    initial=fruit['potion'][0];early=fruit['potion'][1];final=fruit['potion'][-1]
    assert initial['state']['belt']==['Fruit Juice','SmokeBomb'] and early['state']['belt']==['Fruit Juice','Potion Slot']
    assert early['state']['screen']=='HAND_SELECT' and early['potion_slots'][0]['can_use']
    assert fruit['used_while_escaping'] and final['max_hp']==early['max_hp']+5 and final['state']['hp']==early['state']['hp']+5
    write(HERE/'ESCAPE_TIMING.json',dict(seed=15,original_prefix_each=60,isolated_fixture='two original potions placed in the selected hand once',
        no_input='Without another action the game leaves the picker by itself for an empty combat reward.',
        confirm='Immediate Confirm moved the actual selected Strike UUID into the discard pile before escape.',
        potion='Immediate Fruit Juice before the escape timer finished added 5 current and max HP, retained in the reward screen.',
        transient_original_choices=variation,while_fleeing_max_hp=early['max_hp'],after_immediate_fruit_max_hp=final['max_hp'],files=['NATIVE_FRUIT_SMOKE.json','NATIVE_SMOKE_CONFIRM.json','NATIVE_FRUIT_DURING_ESCAPE.json'],
        simulator_v6_status='partial: no explicit clock/wait control at a pending escape, smoke not advertised in an open hand'))
    print('verified',early['max_hp'],final['max_hp'])
if __name__=='__main__':run()
