"""Measure the public-interface gap against each original physical choice in a living dual-Fungi room."""
import gzip
import json
from ...background_native.offscreen_probe import RETAIL
from ..registered_remaining_deaths.capture import replay, snapshot, step, d
from ..registered_wing_and_split import edition
from .source import HERE

def original(tag):
    path=HERE/f'ORIGINAL_{tag}.json.gz'
    doc=json.loads(gzip.decompress(path.read_bytes()))
    assert doc['source']==RETAIL and doc['position']==d.sha(HERE/'CASE_9111.json') and doc['status']=='settled'
    return path,doc

def rights(frame):
    actions=[]
    if frame['screen']=='GRID':
        assert 'choose' in frame['rights'] and not {'cancel','end','play','confirm'}.intersection(frame['rights'])
        return list(range(110,110+len(frame['menu']['cards'])))
    assert frame['screen']=='NONE' and 'end' in frame['rights'] and not any(x[1] or x[2] for x in frame['inventory'])
    for i,c in enumerate(frame['wire']['game_state']['combat_state']['hand']):
        if c['is_playable']:
            assert 'play' in frame['rights']
            if c['has_target']:
                actions.extend((j+1)*10+i for j,m in enumerate(frame['actors']) if not m['is_gone'])
            else:actions.append(i)
    return sorted([*actions,170])

def compare(row,model,links):
    w=row['witness'];pp=model['player']
    assert (row['hp'],row['maximum'],row['gold'])==tuple(model['cash_hp'])
    assert (row['turn'],row['floor'],row['act'],row['player']['energy'],row['player']['block'])==(
        model['rows']['turn']+1,model['stats'][3],model['stats'][4],pp.get('energy',0),pp.get('block',0))
    assert w['powers']=={k[7:].title(): int(n) for k,n in pp.items() if k.startswith('status_')}
    for name,group in zip(('hand','discard','draw','exhaust'),[*model['piles'][:3],model['exhaust']],strict=True):
        for native,card in zip(w[name],group,strict=True):
            assert (native[1],native[2])==(model['names'][card[0]-1],card[2])
            assert links.setdefault(native[0],card[1])==card[1]
    assert len(links)==len(set(links.values()))
    for k in ('ai','card','shuffle'):
        assert list(map(int,w[k]))==model['hidden'][k]
    for a,b,raw in zip(w['enemies'],model['rows']['rows'],row['actors'],strict=True):
        assert (a['id'],a['hp'],not a['gone'],raw['max_hp'],raw['block'])==('FungiBeast',b['hp'],b['targetable'],b['max'],b['block'])
        assert {k.upper().replace(' ','_'):v for k,v in a['powers'].items()}==b['powers']

def inputs(case):
    return replay(edition,case['job'],case['actions'][:-2])

def verify_choice(case,slot):
    path,doc=original(slot)
    source,grid,finish=doc['rows'];links={}
    e,s,f=inputs(case)
    compare(source,snapshot(e,f),links)
    assert rights(source)==[i for i,v in enumerate(f.supported_actions) if v]==[0,170]
    f=step(s,f,0)
    compare(grid,snapshot(e,f),links)
    assert rights(grid)==[i for i,v in enumerate(f.supported_actions) if v]==list(range(110,115))
    raw,stacks,physical=e._r7_skill_grid
    assert [links[x['uuid']] for x in grid['menu']['cards']]==[stacks[2][i][1] for i in physical]
    assert grid['command']==f'choose {slot}'
    chosen=grid['menu']['cards'][slot]
    f=step(s,f,110+slot)
    end=snapshot(e,f)
    compare(finish,end,links)
    assert rights(finish)==[170] and not any(f.supported_actions) and f.action_gaps==('death_boundary_unknown',)
    assert finish['witness']['hand'][-1][0]==chosen['uuid'] and finish['witness']['powers']=={'Vulnerable':2}
    assert [m['hp'] for m in finish['witness']['enemies']]==[0,16]
    assert [(a['stage'],a['hp'],a['amount']) for a in doc['damage']]==[('before_damage',2,3),('after_damage',0,3)]
    return dict(slot=slot,card=chosen['id'],card_instance=links[chosen['uuid']],original_sha256=d.sha(path),ids_compared=len(links),
                actual_next=rights(finish),public_next=[],first_gap=f.action_gaps)

def main():
    case=d.read(HERE/'CASE_9111.json');sign=edition.interface_signature().state_sha256
    assert sign==case['version']
    verified=[verify_choice(case,i) for i in range(5)]
    path,alt=original('1_nonlethal');source,grid,finish=alt['rows']
    assert [m['current_hp'] for m in source['actors']]==[6,16] and [m['current_hp'] for m in finish['actors']]==[3,16]
    assert finish['witness']['powers']=={} and rights(finish)==[170]
    assert grid['menu']['cards'][1]['uuid']==finish['witness']['hand'][-1][0]
    ctrl=dict(original=d.sha(path),hp_after=[3,16],vulnerable=0,next=[170])
    path,turn=original('1_end');source,grid,ending,next_turn=turn['rows']
    assert ending['command']=='end' and rights(ending)==[170] and next_turn['turn']==ending['turn']+1
    report=dict(model_signature=sign,native_jar=RETAIL,case_sha256=d.sha(HERE/'CASE_9111.json'),source_route=case['route'],
       public_input=116,scope='controlled original floor 5 A20 Silent dual Fungi fight, initialized before casting Secret Technique',registered_slot=1,
       choices=verified,nonlethal_control=ctrl,real_end_turn=dict(sha256=d.sha(path),turn=next_turn['turn'],
       hp=next_turn['hp'],energy=next_turn['player']['energy'],enemy_hp=[m['current_hp'] for m in next_turn['actors']],legal=rights(next_turn)))
    d.write(HERE/'RESULT.json',report)
    print(len(verified),'separate card choices checked, end-turn omission, next original turn',next_turn['turn'])
if __name__=='__main__':main()
