import gzip,json
from pathlib import Path
from ..plan import HERE,io


def inspect():
    full=HERE/'3839-cleared'
    def lines(name):return [json.loads(x) for x in gzip.open(full/name,'rt')]
    journal=lines('ACTIONS.jsonl.gz');wire=lines('wire.jsonl.gz')
    records=lines('native_oracle.jsonl.gz');logs={r['seq']:r for r in records};q=lambda n:logs[n]['data']['payload']
    controls=json.load(gzip.open(full/'CONTROLS.json.gz','rt'));plan=io.read(full/'PLAN.json')
    claim=journal[162];assert claim['command']=='choose 1' and claim['before']['raw']['game_state']['choice_list']==['relic','sapphire_key']
    capture=claim['after']['raw']['capture_alignment'];assert capture['native_record_sequence']==710
    assert logs[710]['kind']=='native_capture' and not logs[710]['data']['post']['public_run_keys']['sapphire']
    early=q(709);settled=q(711);assert not early['public_run_keys']['sapphire'] and settled['public_run_keys']['sapphire']
    assert early['screen']==settled['screen']=='COMBAT_REWARD' and early['stable_decision'] and settled['stable_decision']
    assert early['public_ui']==settled['public_ui'] and early['public_ui']['fields']['rewards']==[]
    assert controls[163]['commands']==[[105,'potion discard 0'],[171,'proceed']]
    next_input=next(x for x in wire if x['index']==163 and x['command']=='proceed')
    assert logs[710]['unix_ms']<logs[711]['unix_ms']<next_input['at']*1000<logs[712]['unix_ms']<=logs[713]['unix_ms']
    assert logs[712]['kind']=='native_control_consumed' and q(713)['public_run_keys']['sapphire'] and q(713)['screen']=='MAP'
    assert bool(plan['rows'][160]['after']['keys'][2])
    powered=journal[169]['after']['raw']['game_state']['combat_state']['player']['powers']
    power=next(x for x in powered if x['id']=='DuplicationPower')
    assert power['name']=='Duplication' and power['amount']==1
    final=journal[-1];last=final['after']['raw']['game_state']
    assert final['command']=='end' and final['before']['raw']['game_state']['current_hp']==6 and last['current_hp']==0
    assert last['screen_type']=='GAME_OVER' and not last['screen_state']['victory']
    assert plan['rows'][-1]['after']['hp']==0 and plan['rows'][-1]['after']['actions']==[]
    branches={}
    for tag in ('leave','discard'):
        p=HERE/'key_window'/(tag+'.json');r=io.read(p)
        assert r['registered_source']==io.sha(full/'ACTIONS.jsonl.gz') and r['source']==io.read(full/'RESULT.json')['source']
        assert r['rows'][0]['belt'][0]==['DuplicationPotion',False,True]
        follow=r['follow'];events=r['events'];commands=[e for e in events if e['kind']=='native_command']
        assert [e['command'] for e in commands]==['choose 1',follow] and all(not e['sapphire'] for e in commands)
        effect=[e for e in events if e['ns']>commands[-1]['ns'] and e['kind']=='frame']
        assert not effect[0]['sapphire'] and effect[-1]['sapphire'] and effect[0]['screen']==effect[-1]['screen']
        assert effect[0]['belt']==effect[-1]['belt'] and effect[0]['offers']==effect[-1]['offers']==[]
        if tag=='leave':assert effect[0]['screen']=='MAP' and r['rows'][-2]['options']==r['rows'][-1]['options'] and len(r['rows'][-1]['options'])>0
        else:assert effect[0]['screen']=='COMBAT_REWARD' and effect[0]['belt']==['Potion Slot']*4
        assert all((x['hp'],x['gold'])==(48,130) for x in events)
        branches[tag]=dict(sha256=io.sha(p),original_command=follow,keys_at_command=False,sapphire_before_and_after=[False,True],
            resulting_screen=effect[0]['screen'],resulting_belt=effect[0]['belt'],choices=r['rows'][-1]['options'],interval_ms=effect[-1]['ms']-effect[0]['ms'])
    return dict(first_raw=dict(native_input=16,field='hand',resolved='Encoded row ranks and original UUID order match.'),
        first_observable_state_difference=dict(native_input=163,model_input=161,field='keys.sapphire',original=False,model=True,
            source_capture=710,source_early=709,source_auto_settle=711,source_first_map=713,available_controls=controls[163]['commands'],
            delay_after_capture_ms=logs[711]['unix_ms']-logs[710]['unix_ms'],
            elapsed_from_grant_to_input_ms=round(next_input['at']*1000-logs[711]['unix_ms']),actual_mapping=next_input),
        power_name=dict(native_input=170,actual=power,encoded='duplication',amount=1),
        terminal=dict(native_input=188,prior_hp=6,current_hp=0,model_legal=[],original_screen=last['screen_type'],
            different_fields=['enemy_intents','incoming']),controls=branches,first_outcome_change_on_registered_route=None)


if __name__=='__main__':io.write(HERE/'key_window/VERIFIED.json',inspect())
