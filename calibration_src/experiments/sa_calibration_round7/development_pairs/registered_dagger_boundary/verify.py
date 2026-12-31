"""Check the native end-turn against the registered physical trace and report projection limits."""
from pathlib import Path

from ... import campaign
from ...double_split.coordinates import encode

HERE = Path(__file__).resolve().parent
ORDERS = [[0,1,2,3,4,5,6],[0,7,1,2,3,8,4,5,6]]
POSITIONS = [(0,1,3,4,5),(0,1,4,5,7)]
LIVE = [(1,3,5),(1,4,5)]

def compare(case, retail, moment, row, idx):
    sim=case[moment]
    words=case[moment+'_moves']
    native=row['hidden']
    all_actors=native['actors']
    assert [m['identity'] for m in all_actors] == ORDERS[idx]
    assert tuple(i for i,m in enumerate(all_actors) if m['hp']>0) == LIVE[idx]
    assert tuple(row[k] for k in ('floor','act','hp','maximum','gold','energy','block')) == (
        40,3,*sim['cash_hp'],sim['player'].get('energy',0),sim['player'].get('block',0))
    assert row['turn'] == int(sim['player']['turn']) + 1
    assert {'end','play'} <= set(row['rights'])
    for key,want in zip(('hand','discard','draw','exhaust'),[*sim['piles'][:3],sim['exhaust']]):
        actual=[(item[0],item[1]) for item in row[key]]
        assert actual == [(sim['names'][c[0]-1],c[2]) for c in want],key
    for key in ('ai','shuffle','card'):
        target=words[key]
        if key=='ai':target=[target[1],target[2],target[0]]
        assert list(map(int,native[key])) == [w%(1<<64) for w in target]
    for slot,pos in enumerate(POSITIONS[idx]):
        q=sim['rows']['rows'][slot]
        n=all_actors[pos]
        assert (q['id'].lower(),q['hp'],q['max'],q['block']) == (n['id'].lower(),n['hp'],n['max'],n['block'])
        if q['hp']:
            assert q['powers'].get('POISON',0) == n['powers'].get('Poison',0)
    return dict(original_bodies=len(all_actors),order=ORDERS[idx],live_positions=LIVE[idx],
                hp=row['hp'],energy=row['energy'],block=row['block'],turn=row['turn'],
                original_rights=row['rights'],simulator_public_actions=sim['public'])

def run():
    case=campaign.read(HERE/'CASE_2069.json')
    retail=campaign.read(HERE/'RETAIL_2069.json')
    assert retail['status']=='settled' and len(retail['rows'])==2
    assert retail['physical_case']==campaign.sha(HERE/'CASE_2069.json')
    assert case['job']['seed']==retail['seed']==6967949284902067607
    assert case['last_action']==170 and retail['rows'][0]['command']=='end'
    first,last=[compare(case,retail,m,r,i) for i,(m,r) in enumerate(zip(('before','after'),retail['rows']))]
    assert last['simulator_public_actions']==[] and not last['original_rights']==[]
    after=case['after']
    assert len(after['rows']['physical_order'])==9 and after['gaps']==['reptomancer_retired_history_unverified']
    native=retail['rows'][1]['hidden']['actors']
    assert after['rows']['rows'][4]['powers']['POISON']==2 and native[7]['powers']=={}
    try:
        encode('play',0,7)
    except ValueError:
        pass
    else:
        raise ValueError('Target contract changed; verify this case again')
    historical=campaign.read(HERE/'HISTORICAL.json')
    assert len(historical)==2 and all(record['matched'] for record in historical.values())
    report=dict(index=case['job']['index'],seed=retail['seed'],strategy=case['job']['strategy'],
        edition=case['candidate'],action_number=627,action=170,scope='controlled original room restored before the end-turn; simulator replay from reset',
        retail_jar=retail['source'],before=first,after=last,physical_order=after['rows']['physical_order'],
        verified=['object identities and order','living slots and HP','player HP, maximum, gold, energy and block',
            'ordered card IDs and upgrade counts in four piles','AI, card and shuffle RNG words and counters'],
        source_files={p:campaign.sha(HERE/p) for p in ('CASE_2069.json','RETAIL_2069.json','HISTORICAL.json')},
        same_width_repair=False,public_menu_missing=True,historical_controls=historical,
        cause='nine original objects exceed the seven physical rows in the signed observer; old observer publishes empty legal mask',
        separate_raw_difference=dict(storage_slot=4,original_position=7,original_powers=native[7]['powers'],
                                     simulator_poison=after['rows']['rows'][4]['powers']['POISON']))
    campaign.write(HERE/'PAIRED_2069.json',report)
    print('verified seven to nine, living positions',last['live_positions'],'physical projection unresolved')
if __name__=='__main__':
    run()
