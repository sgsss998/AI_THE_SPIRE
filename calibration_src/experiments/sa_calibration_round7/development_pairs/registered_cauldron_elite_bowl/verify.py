import argparse,gzip,hashlib,json
from pathlib import Path
def read(path):return json.loads(path.read_bytes())
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def verify(root):
    path=root/'INPUT_4925.json';data=read(path);natural=read(root/'NATURAL_4925.json')
    route_file=root/'ROUTE_4925.json.gz';row=json.loads(gzip.decompress(route_file.read_bytes()))
    assert natural['route']==sha(route_file) and row['actions'][:318]==data['inputs']
    assert len(row['actions'])==412 and row['engine_floor']==16 and row['reason']=='loss'
    assert row['determinism']['matched'] and row['trace_sha256']==row['determinism']['repeat_trace_sha256']
    assert row['seed']==data['job']['seed'] and row['strategy']==data['job']['strategy']
    assert row['process_rng']['process_initial_words']==data['job']['process_rng']['initial_words']
    assert natural['incomplete']==0 and not natural['gaps'] and natural['first_semantic'] is None
    assert dict(data['before']['held'])['Velvet Choker']==5 and {'Paper Crane','Cauldron'}<=set(dict(data['before']['held']))
    count=0
    for branch in ('bowl','card'):
        op=root/f'ORIGINAL_4925_{branch}.json';o=read(op);r=read(root/f'PAIRED_4925_{branch}.json')
        assert o['input']==sha(path) and o['source']=='880ca5646d02065a061bbbdf7cc106dc1443d5afc6b9560f512486b098fd627b'
        assert o['event']==[dict(page='NONE',enemies=['GremlinNob'],cmd='play 1 0')] and o['status']=='settled'
        first,last=o['rows'][0],o['rows'][-1]
        assert dict(first['relics'])['Velvet Choker']==-1 and dict(last['relics'])['Lizard Tail']==-1
        assert last['gold']-first['gold']==31 and last['belt'][0][0]=='SteroidPotion'
        delta=2 if branch=='bowl' else 0
        assert last['hp']-first['hp']==last['max_hp']-first['max_hp']==delta
        assert len(last['deck'])-len(first['deck'])==int(branch=='card')
        assert r['original']==sha(op) and r['signature']==natural['signature'] and r['matched'] and r['first'] is None
        assert all(c['equal'] and c['want']==c['got'] for c in r['checks'])
        count+=len(r['checks'])
    return dict(signature=natural['signature'],original_runs=2,comparisons=count,natural=natural)
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--evidence',type=Path,default=Path(__file__).resolve().parent)
    print(json.dumps(verify(a.parse_args().evidence),indent=2))
