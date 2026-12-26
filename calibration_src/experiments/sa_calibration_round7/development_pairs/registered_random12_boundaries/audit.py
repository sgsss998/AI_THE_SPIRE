"""Adjudicate the two measured animation boundaries against actual updates and a contrary input."""
import copy
import gzip
import json
from .original import HERE, campaign
from ...background_native.offscreen_probe import RETAIL

files = campaign.files
SOURCE = HERE.parent.parent / 'background_native/development/random12/recording'


def packed(path):
    with gzip.open(path, 'rt') as stream:
        return json.load(stream)


def hold(d, journal):
    assert d['source'] == RETAIL and d['trace'] == files.sha(SOURCE/'ACTIONS.jsonl')
    assert [(x['index'], x['command']) for x in d['executed']] == [
        (x['index'], x['command']) for x in journal[:100]]
    reports = []
    for key, (a, b) in d['holds'].items():
        rows = [r for r in d['updates'] if a <= r['frame'] <= b]
        assert [r['frame'] for r in rows] == list(range(a,b+1)) and len(rows) >= 300
        stable = []
        states = []
        for r in rows:
            living, dead = r['actors']
            assert living['id']=='FuzzyLouseNormal' and living['hp']==15 and not living['gone']
            assert dead['id']=='FuzzyLouseDefensive' and dead['gone'] and dead['dying'] and dead['hp']==0
            assert r['powers']=={'Dexterity':2}
            value = (dead['dead'],dead['powers'])
            if not states or value != states[-1][1:]:
                states.append((r['frame'], *value))
            normal = copy.deepcopy(r)
            del normal['frame']
            for field in ('timer','dead','powers'):
                del normal['actors'][1][field]
            stable.append(normal)
            assert bool(dead['dead']) == (dead['timer'] < 0)
        assert all(r == stable[0] for r in stable)
        packets = [copy.deepcopy(w['raw']) for w in d['wire'] if w['sent']==int(key) and a<=w['native_tick']<=b]
        assert len(packets)>=2
        for packet in packets:
            del packet['game_state']['combat_state']['monsters'][1]['powers']
        assert all(p==packets[0] for p in packets)
        reports.append(dict(index=int(key),frames=len(rows),wire_packets=len(packets),states=states,
                            unchanged_streams=['ai','card','shuffle','misc','hp_rng']))
    assert [r['index'] for r in reports]==[99,100]
    assert [s[1:] for s in reports[0]['states']]==[(False,{'Weakened':1}),(True,{})]
    assert [s[1:] for s in reports[1]['states']]==[(True,{})]
    return reports


def source_case(label):
    d=packed(HERE/f'RETAIL_{label}.json.gz')
    assert d['status']=='settled' and d['source']==RETAIL and d['archive']==files.sha(SOURCE/'ACTIONS.jsonl')
    assert d['fixture_sources']=={'Watch.java':files.sha(HERE/'Watch.java')}
    return d


def target_controls():
    out={}
    for name,ordinal in [('strike_living',0),('strike_corpse',1)]:
        d=source_case(name)
        assert d['at']==99 and d['button']==f'play 3 {ordinal}'
        bef, aft = (copy.deepcopy(d[phase]) for phase in ('before','after'))
        cs, end = (q['game_state']['combat_state'] for q in (bef,aft))
        assert cs['hand'][2]['id']=='Strike_G' and cs['player']['energy']==2
        assert [(x['id'],x['current_hp']) for x in cs['monsters']]==[('FuzzyLouseNormal',15),('FuzzyLouseDefensive',0)]
        if ordinal:
            assert 'cannot be played with the selected target' in d['response']
            for c in (cs,end):del c['monsters'][1]['powers']
            assert bef==aft
        else:
            assert end['player']['energy']==1 and [m['current_hp'] for m in end['monsters']]==[9,0]
            assert cs['hand'][2]['uuid'] not in [c['uuid'] for c in end['hand']]
        out[name]=dict(button=d['button'],energy=end['player']['energy'],hp=[m['current_hp'] for m in end['monsters']])
    return out


def key_controls(journal):
    row=journal[233]
    assert row['command']=='choose 0' and row['before']['raw']['game_state']['screen_state']['rewards']==[
        {'reward_type':'EMERALD_KEY'},{'reward_type':'CARD'}]
    assert row['after']['raw']['game_state']['screen_state']['rewards']==[{'reward_type':'CARD'}]
    results=[]
    for label in ('green_wait','green_leave'):
        d=source_case(label)
        assert d['at']==234 and d['button']==(None if label=='green_wait' else 'proceed')
        assert d['before']['game_state']['choice_list']==['card']
        updates=d['updates'];assert len(updates)>120
        ticks=[r['tick'] for r in updates]
        assert ticks==list(range(ticks[0],ticks[-1]+1))
        flags=[r['emerald'] for r in updates]
        assert not flags[0] and flags[-1] and flags==sorted(flags)
        assert all(r['floor']==10 and r['hp']==13 and r['gold']==120 and not (r['sapphire'] or r['ruby']) for r in updates)
        if label=='green_wait':
            assert d['before']==d['after'] and all(r['screen']=='COMBAT_REWARD' for r in updates)
        else:
            assert updates[1]['screen']=='MAP' and not updates[1]['emerald'] and d['after']['game_state']['screen_type']=='MAP'
        results.append(dict(branch=label,frames=len(updates),elapsed_ticks=flags.index(True)))
    assert results[0]['elapsed_ticks']==results[1]['elapsed_ticks']>1
    return results


def bind_observation(r, j):
    # Require both the actual journal boundary and the specific measured physical facts.
    ph = r['phase']
    raw = j[r['index']-1][ph]['raw']['game_state']
    if r['kind']=='uncertain_corpse_powers':
        a, = r['evidence']['actors']
        assert a==dict(id='FuzzyLouseDefensive',hp=0,dying=True,dead=False,native={'weakened':1},model={})
        assert raw['floor']==5
        monster=raw['combat_state']['monsters'][1]
        assert monster['id']==a['id'] and monster['is_gone'] and monster['current_hp']==0
        assert [(p['id'],p['amount']) for p in monster['powers']]==[('Weakened',1)]
        return 'dead_louse_animation'
    assert r['kind']=='state' and r['fields']=={'keys':dict(model=[False,True,False],original=[False,False,False])}
    assert raw['floor']==10 and raw['screen_type']=='COMBAT_REWARD' and raw['choice_list']==['card']
    assert j[233]['index']==234 and ((r['index'],ph) in ((234,'after'),(235,'before')))
    return 'green_key_animation'


def run():
    journal=[json.loads(s) for s in (SOURCE/'ACTIONS.jsonl').read_bytes().splitlines()]
    chaos=files.read(HERE/'chaos/AUDIT_12.json'); replay=packed(HERE/'originals/12.json.gz')
    assert chaos['signature']==replay['signature']['state_sha256'] and chaos['journal']==replay['journal_sha256']
    assert chaos['checked']==replay['checked_original_inputs']==len(journal)==428
    assert len(chaos['verified'])==1 and len(chaos['verified'][0]['casts'])==3
    holds=hold(packed(HERE/'RETAIL_louse_wait.json.gz'),journal);targets=target_controls();keys=key_controls(journal)
    findings=chaos['remaining']
    assert {(r['index'],r['phase']) for r in findings}=={(99,'after'),(100,'before'),(234,'after'),(235,'before')}
    adjudicated=[dict(index=r['index'],phase=r['phase'],physical_cause=bind_observation(r,journal)) for r in findings]
    negative=[]
    for field in ('actor_hp','actor_power','wrong_key','wrong_boundary'):
        r=copy.deepcopy(findings[0 if field.startswith('actor') else 2])
        if field=='actor_hp':r['evidence']['actors'][0]['hp']=1
        elif field=='actor_power':r['evidence']['actors'][0]['native']={'vulnerable':1}
        elif field=='wrong_key':r['fields']['keys']['model']=[True,False,False]
        else:r['index']=230
        try:bind_observation(r,journal)
        except (AssertionError,KeyError,IndexError,ValueError):negative.append(field)
        else:raise AssertionError(('corruption accepted',field))
    pair,=replay['terminal_pairs']
    assert pair['native']==pair['model'] and not pair['native']['won']
    artifact_names=['chaos/AUDIT_12.json','originals/12.json.gz','ROOM.json']+[
        'RETAIL_'+name+'.json.gz' for name in ('strike_living','strike_corpse','green_wait','green_leave','louse_wait')]
    out=dict(seed=str(int(replay['seed'])%(1<<64)),original_inputs=len(journal),native_states=replay['distinct_checked_native_states'],
             compared_field_groups=replay['field_group_checks'],signature=chaos['signature'],terminal=pair,measured_decision_differences=0,
             animation_boundaries=adjudicated,physical_original_intervals=holds,target_controls=targets,key_controls=keys,
             rejected_corruptions=negative,artifacts={name:files.sha(HERE/name) for name in artifact_names})
    files.write(HERE/'AUDIT.json',out)
    print(out['seed'],out['terminal'],out['measured_decision_differences'])

if __name__=='__main__':run()
