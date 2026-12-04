import argparse,gzip,hashlib,json
from pathlib import Path
def read(path):return json.loads(path.read_bytes())
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def run(root):
    path=root/'INPUT_3401.json';data=read(path);natural=read(root/'NATURAL_3401.json')
    route_file=root/'ROUTE_3401.json.gz';route=json.loads(gzip.decompress(route_file.read_bytes()))
    assert natural['route']==sha(route_file) and route['actions'][:564]==data['inputs']
    assert len(route['actions'])==697 and route['engine_floor']==33 and route['reason']=='loss'
    assert route['determinism']['matched'] and route['trace_sha256']==route['determinism']['repeat_trace_sha256']
    assert route['seed']==data['job']['seed'] and route['strategy']==data['job']['strategy']
    assert route['process_rng']['process_initial_words']==data['job']['process_rng']['initial_words']
    assert natural['incomplete']==0 and natural['first_semantic'] is None and not natural['gaps']
    assert [(x['step'],x['action']) for x in data['starts']]==[(518,110),(537,111)]
    assert data['last']['card']=='Bane' and data['last']['enemies'][0]['powers']['POISON']==10
    assert [m['hp'] for m in data['last']['enemies']]==[14,0]
    count=0
    for branch in ('gold','relic'):
        op=root/f'ORIGINAL_3401_{branch}.json';orig=read(op);pair=read(root/f'PAIRED_3401_{branch}.json')
        assert orig['input']==sha(path) and orig['source']=='880ca5646d02065a061bbbdf7cc106dc1443d5afc6b9560f512486b098fd627b'
        assert orig['status']=='settled' and [m['enemies'] for m in orig['event'] if 'enemies' in m]==[['SlaverBlue','SlaverRed'],['SlaverBoss','GremlinNob']]
        assert [m['cmd'] for m in orig['event'] if m.get('options')==['cowardice','victory']]==['choose 1']
        first,last=orig['rows'][0],orig['rows'][-1]
        assert first['options']==['relic','relic','gold','card'] and last['gold']-first['gold']==100
        assert {(k,v) for k,v in last['relics'] if k in ('Gambling Chip','StrikeDummy')}=={('Gambling Chip',-1),('StrikeDummy',-1)}
        assert all(r['options']==['sneaky strike+'] for r in orig['rows'] if r['screen']=='CARD_REWARD')
        assert len(last['deck'])-len(first['deck'])==1 and last['hp']==first['hp']==16
        assert pair['original']==sha(op) and pair['signature']==natural['signature'] and pair['matched'] and pair['first'] is None
        assert all(v['equal'] and v['want']==v['got'] for v in pair['checks'])
        count+=len(pair['checks'])
    return dict(signature=natural['signature'],original_runs=2,comparisons=count,natural=natural)
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--evidence',type=Path,default=Path(__file__).resolve().parent)
    print(json.dumps(run(a.parse_args().evidence),indent=2))
