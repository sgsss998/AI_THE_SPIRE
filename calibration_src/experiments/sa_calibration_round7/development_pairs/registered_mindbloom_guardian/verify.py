import argparse
import gzip
import hashlib
import json
from pathlib import Path

def read(path):
    return json.loads(path.read_bytes())

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def run(p):
    source=p/'INPUT_5192.json'
    data=read(source)
    natural=read(p/'NATURAL_5192.json')
    route_file=p/'ROUTE_5192.json.gz'
    route=json.loads(gzip.decompress(route_file.read_bytes()))
    assert natural['route']==sha(route_file) and route['actions'][:747]==data['inputs']
    assert len(route['actions'])==981 and route['engine_floor']==46 and route['reason']=='loss'
    assert natural['incomplete']==0 and natural['first_semantic'] is None and natural['first_partial'] is None
    assert route['determinism']['matched'] and route['determinism']['repeat_trace_sha256']==route['trace_sha256']
    assert route['seed']==data['job']['seed'] and route['strategy']==data['job']['strategy']
    assert route['process_rng']['process_initial_words']==data['job']['process_rng']['initial_words']
    actor,=data['finish']['actors']['rows']
    assert actor['id']=='THE_GUARDIAN' and (actor['hp'],actor['block'])==(14,0)
    assert actor['powers']==dict(POISON=6,WEAK=1,SHARP_HIDE=4,STRENGTH=-1)
    assert data['finish']['hand'][6][:2]==['Dagger Spray',0] and data['finish']['battle_raw'][2]==8
    count=0
    for branch in ('relic','card'):
        path=p/f'ORIGINAL_5192_{branch}.json'
        original=read(path)
        pair=read(p/f'PAIRED_5192_{branch}.json')
        assert original['source']=='880ca5646d02065a061bbbdf7cc106dc1443d5afc6b9560f512486b098fd627b'
        assert original['input']==sha(source) and original['status']=='settled'
        assert original['event'][0]['options'][0]=='i am war' and original['event'][0]['cmd']=='choose 0'
        assert original['event'][1]==dict(page='NONE',enemies=['TheGuardian'],cmd='play 1')
        first,last=original['rows'][0],original['rows'][-1]
        assert first['hp']==last['hp']==32 and first['gold']==159 and last['gold']==184
        assert first['rewards'][0]['gold']==25 and last['relics'][-1]==['Pocketwatch',-1]
        assert all(dict(row['relics'])['Pen Nib']==2 and dict(row['relics'])['Nunchaku']==1 for row in original['rows'])
        assert all(potion[0]=='Potion Slot' for row in original['rows'] for potion in row['belt'])
        assert len(last['deck'])==len(first['deck'])+1
        assert pair['original']==sha(path) and pair['signature']==natural['signature']
        assert pair['matched'] and pair['first'] is None and pair['ended_on_record']
        assert all(c['equal'] and c['want']==c['got'] for c in pair['checks'])
        count+=len(pair['checks'])
    return dict(signature=natural['signature'],original_runs=2,comparisons=count,
                natural={k:natural[k] for k in ('index','old_stop','steps','floor','end','incomplete')})

if __name__=='__main__':
    a=argparse.ArgumentParser()
    a.add_argument('--evidence',type=Path,default=Path(__file__).resolve().parent)
    print(json.dumps(run(a.parse_args().evidence),indent=2))
