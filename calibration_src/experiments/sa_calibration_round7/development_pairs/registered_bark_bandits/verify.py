import argparse,gzip,hashlib,json
from pathlib import Path
def rd(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def verify(root):
    src=root/'INPUT_4303.json';d=rd(src);n=rd(root/'NATURAL_4303.json');path=root/'ROUTE_4303.json.gz';t=json.loads(gzip.decompress(path.read_bytes()))
    assert n['route']==sha(path) and t['actions'][:n['old_stop']]==d['inputs'] and len(t['actions'])==n['steps']>n['old_stop']==len(d['inputs'])
    assert t['determinism']['matched'] and t['determinism']['repeat_trace_sha256']==t['trace_sha256'] and t['seed']==d['job']['seed'] and t['strategy']==d['job']['strategy']
    assert t['process_rng']['process_initial_words']==d['job']['process_rng']['initial_words']
    total=0
    for mode in ('mask','card'):
        p=root/f'ORIGINAL_4303_{mode}.json';o=rd(p);c=rd(root/f'PAIRED_4303_{mode}.json')
        assert o['source']=='880ca5646d02065a061bbbdf7cc106dc1443d5afc6b9560f512486b098fd627b' and o['input']==sha(src) and o['status']=='settled'
        assert o['event'][0]['options']==['pay','fight!'] and o['event'][0]['cmd']=='choose 1'
        assert o['event'][1]['enemies']==['BanditChild','BanditLeader','BanditBear']
        assert o['rows'][0]['options']==['gold','relic','card'] and o['rows'][0]['rewards'][0]['gold']==25
        assert o['rows'][-1]['relics'][-1]==['Red Mask',-1] and o['rows'][-1]['gold']-o['rows'][0]['gold']==25
        assert c['input']==sha(p) and c['signature']==n['signature'] and c['matched'] and c['first'] is None
        assert all(v['equal'] and v['original']==v['observed'] for v in c['checks'])
        total+=len(c['checks'])
    return dict(signature=n['signature'],original_wins=2,comparisons=total,natural={k:n[k] for k in ('index','old_stop','steps','floor','end','gaps','incomplete')})
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--evidence',type=Path,default=Path(__file__).resolve().parent)
    print(json.dumps(verify(p.parse_args().evidence),indent=2))
