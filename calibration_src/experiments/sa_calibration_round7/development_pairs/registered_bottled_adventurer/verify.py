import argparse,json,gzip,hashlib
from pathlib import Path
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def run(p):
    src=p/'INPUT_3934.json';d=read(src);n=read(p/'NATURAL_3934.json');r=p/'ROUTE_3934.json.gz';route=json.loads(gzip.decompress(r.read_bytes()))
    assert n['route']==sha(r) and route['actions'][:n['old_stop']]==d['inputs'] and len(route['actions'])==n['steps']>n['old_stop']==len(d['inputs'])
    assert route['determinism']['matched'] and route['determinism']['repeat_trace_sha256']==route['trace_sha256']
    assert route['seed']==d['job']['seed'] and route['strategy']==d['job']['strategy'] and route['process_rng']['process_initial_words']==d['job']['process_rng']['initial_words']
    count=0
    for branch in ('relic','card'):
        path=p/f'ORIGINAL_3934_{branch}.json';o=read(path);c=read(p/f'PAIRED_3934_{branch}.json')
        assert o['source']=='880ca5646d02065a061bbbdf7cc106dc1443d5afc6b9560f512486b098fd627b' and o['status']=='settled' and o['input']==sha(src)
        assert o['event'][-2]['options']==['fight','leave'] and o['event'][-1]['enemies']==['Sentry']*3
        assert all(r['bottled']==[12,'Neutralize'] and r['deck'][12][:2]==['Neutralize',1] for r in o['rows'])
        assert o['rows'][0]['rewards'][0]['gold']==30 and o['rows'][-1]['relics'][-1]==['Darkstone Periapt',-1]
        assert c['original']==sha(path) and c['signature']==n['signature'] and c['matched'] and c['first'] is None
        assert all(v['equal'] and v['want']==v['got'] for v in c['checks'])
        count+=len(c['checks'])
    return dict(signature=n['signature'],original_runs=2,comparisons=count,natural={k:n[k] for k in ('index','old_stop','steps','floor','end','gaps','incomplete')})
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--evidence',type=Path,default=Path(__file__).resolve().parent)
    print(json.dumps(run(a.parse_args().evidence),indent=2))
