"""Validate each source witness against this single behavior and the full original policy replay."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path

ORIGINAL = '880ca5646d02065a061bbbdf7cc106dc1443d5afc6b9560f512486b098fd627b'
SOURCES = {18:('registered_ectoplasm_next_fight','Chosen',10,43,'play 1 0'),
           20:('registered_ectoplasm_city_loot','Shelled Parasite',20,28,'play 1 0'),
           22:('registered_ectoplasm_city_rewards','SnakePlant',11,21,'end')}
def read(path):return json.loads(path.read_bytes())
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def verify(root):
    inputs=read(root/'INPUT_5965.json')
    route=root/'ROUTE_5965.json.gz'
    full=json.loads(gzip.decompress(route.read_bytes()))
    result=read(root/'NATURAL_5965.json')
    assert result['route']==digest(route) and full['determinism']['matched']
    assert full['trace_sha256']==full['determinism']['repeat_trace_sha256']
    assert full['actions'][:383]==inputs['inputs'] and result['steps']>383 and result['first_semantic'] is None
    assert result['steps']==429 and result['floor']==24 and result['end']=='loss'
    assert not result['gaps'] and result['incomplete']==0 and result['first_partial'] is None
    assert full['seed']==inputs['job']['seed'] and full['strategy']==inputs['job']['strategy']
    assert full['process_rng']['process_initial_words']==inputs['job']['process_rng']['initial_words']
    count=0
    for floor,(name,enemy,gold,health,cmd) in SOURCES.items():
        for branch in ('bowl','card'):
            case=root.parent/name
            path=case/f'ORIGINAL_5965_{branch}.json'
            orig=read(path)
            pair=read(root/f'PAIRED_F{floor}_{branch}.json')
            assert orig['source']==ORIGINAL and orig['input']==digest(case/'INPUT_5965.json')
            assert orig['event']==[dict(page='NONE',enemies=[enemy],cmd=cmd)] and orig['status']=='settled'
            first,last=orig['rows'][0],orig['rows'][-1]
            assert first['rewards']==[dict(gold=gold,reward_type='GOLD'),dict(reward_type='CARD')]
            assert first['hp']==health and first['max_hp']==66 and first['gold']==last['gold']==0
            gain=2 if branch=='bowl' else 0
            assert last['hp']-first['hp']==last['max_hp']-first['max_hp']==gain
            assert len(last['deck'])-len(first['deck'])==int(branch=='card')
            assert pair['signature']==result['signature'] and pair['original']==digest(path)
            assert pair['matched'] and pair['first'] is None and pair['ended_on_record']
            assert all(c['got']==c['want'] and c['equal'] for c in pair['checks'])
            count+=len(pair['checks'])
    return dict(signature=result['signature'],original_runs=6,new_original_runs=2,comparisons=count,natural=result)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--evidence',type=Path,default=Path(__file__).resolve().parent)
    print(json.dumps(verify(p.parse_args().evidence),indent=2))
