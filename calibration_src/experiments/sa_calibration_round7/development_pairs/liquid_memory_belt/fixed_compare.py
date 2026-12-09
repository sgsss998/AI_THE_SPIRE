import json,gzip
from hashlib import sha256
from .fixed_original import HERE,CASES,CARDS
from .audit_original import ids
def run(actual_enemy=False):
    sample=json.loads((HERE/'FIXED.json').read_text())['trials']
    result=[]
    for seed,position in CASES.items():
        mode='discard' if seed==8000016 else 'drink'
        trial=next(t for t in sample if t['seed']==seed and t['index']==position and t['mode']==mode)
        suffix='matched' if actual_enemy else 'settled'
        path=HERE/f'fixed-{seed}-{suffix}.json.gz'
        rows=json.load(gzip.open(path))['rows'];assert len(rows)==4
        orig,grid,queued,post=[r['snapshot']['game_state'] for r in rows]
        expected=[CARDS[c[0]] for c in trial['grid']]
        group=orig['combat_state']['discard_pile']
        assert [c['id'] for c in group]==expected
        assert [c['id'] for c in orig['combat_state']['hand']]==[CARDS[c[0]] for c in trial['hand_before']]
        assert ids(grid['screen_state']['cards'])==ids(queued['screen_state']['cards'])==ids(group)
        assert rows[2]['command']==f'choose {position}'
        assert grid['combat_state']==queued['combat_state']
        assert grid['combat_state']['monsters'][0]['current_hp']==trial['original_hp']
        enemy=grid['combat_state']['monsters'][0]
        if actual_enemy:
            wire,hp,mx,block=trial['enemies_before'][0][:4]
            assert enemy['id']=={15:'Cultist',29:'JawWorm'}[wire] and (enemy['current_hp'],enemy['max_hp'],enemy['block'])==(hp,mx,block)
        slot=trial['slot'];pot=grid['potions'][slot]
        assert (pot['can_use'],pot['can_discard'])==(mode=='drink',True)
        assert grid['potions'][1-slot]['id']==queued['potions'][slot]['id']=='Potion Slot'
        assert rows[1]['command']==f'potion {"use" if mode=="drink" else "discard"} {slot}'
        wanted=group[position]['uuid']
        after=post.get('combat_state')
        if seed==4000027:
            assert post['screen_type']==trial['result']=='COMBAT_REWARD'
        else:
            assert after and ids(after['hand'])==ids(orig['combat_state']['hand'])+[wanted]
            assert ids(after['discard_pile'])==ids(group)[:position]+ids(group)[position+1:]
            assert after['monsters'][0]['current_hp']==trial['result_hp']
            assert post['screen_type']==('HAND_SELECT' if seed==4000047 else 'NONE')
        result.append(dict(seed=seed,seed_role='registered simulator counterexample; original uses a controlled matched grid',picked=position,slot=slot,
            native_discard=[{'name':c['id'],'uuid':c['uuid']} for c in group],native_target=wanted,simulator_target=trial['grid'][position],native_mode=mode,
            original_enemy=[enemy['id'],enemy['current_hp'],enemy['max_hp']],initial_hp=trial['original_hp'],result_hp=trial['result_hp'],native_result=post['screen_type'],public_result=trial['result'],source_sha256=sha256(path.read_bytes()).hexdigest()))
    (HERE/('MATCHED_ENEMIES.json' if actual_enemy else 'FIXED_ORIGINALS.json')).write_text(json.dumps(result,indent=2)+'\n');print('four controlled source grids checked')
if __name__=='__main__':
    import sys
    run('--match-enemy' in sys.argv)
