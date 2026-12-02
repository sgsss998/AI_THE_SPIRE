import argparse,json,gzip,hashlib
from pathlib import Path
def rd(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def verify(p):
    inp=p/'INPUT_5965.json';d=rd(inp);n=rd(p/'NATURAL_5965.json');route=p/'ROUTE_5965.json.gz';r=json.loads(gzip.decompress(route.read_bytes()))
    assert n['route']==sha(route) and r['actions'][:n['old_stop']]==d['inputs'] and len(r['actions'])==n['steps']>n['old_stop']==len(d['inputs'])
    assert r['determinism']['matched'] and r['determinism']['repeat_trace_sha256']==r['trace_sha256'] and r['seed']==d['job']['seed'] and r['strategy']==d['job']['strategy']
    assert r['process_rng']['process_initial_words']==d['job']['process_rng']['initial_words']
    total=0
    for branch in ('bowl','card'):
        ref=p/f'ORIGINAL_5965_{branch}.json';o=rd(ref);c=rd(p/f'PAIRED_5965_{branch}.json')
        assert o['input']==sha(inp) and o['source']=='880ca5646d02065a061bbbdf7cc106dc1443d5afc6b9560f512486b098fd627b' and o['status']=='settled'
        assert o['event'][0]['enemies']==['TheGuardian'] and o['rows'][0]['rewards'][0]['gold']==71
        assert o['rows'][-1]['screen']=='CHEST' and o['rows'][-1]['floor']==17 and all(x['gold']==0 for x in o['rows'])
        assert o['rows'][-1]['max_hp']==o['rows'][0]['max_hp']+(2 if branch=='bowl' else 0)
        assert c['input']==sha(ref) and c['signature']==n['signature'] and c['matched'] and c['first'] is None
        assert all(v['equal'] and v['original']==v['observed'] for v in c['checks'])
        total+=len(c['checks'])
    return dict(signature=n['signature'],original_wins=2,comparisons=total,natural={k:n[k] for k in ('index','old_stop','steps','floor','end','gaps','incomplete')})
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--evidence',type=Path,default=Path(__file__).resolve().parent)
    print(json.dumps(verify(p.parse_args().evidence),indent=2))
