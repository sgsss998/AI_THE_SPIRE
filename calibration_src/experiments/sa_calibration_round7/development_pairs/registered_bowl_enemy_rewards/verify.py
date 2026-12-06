"""Recheck all original card/Bowl claims, signed observations and the final fixed-policy outcomes."""
from pathlib import Path
import argparse,gzip,hashlib,json
CASES=(3779,5965,6709,9163,9449)
GAME='880ca5646d02065a061bbbdf7cc106dc1443d5afc6b9560f512486b098fd627b'
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def verify(root):
    rows=[];count=0;runs=0;sigs=set()
    for i in CASES:
        src=root/f'INPUT_{i}.json';d=read(src);n=read(root/f'NATURAL_{i}.json');sigs.add(n['signature'])
        path=root/f'ROUTE_{i}.json.gz';r=json.loads(gzip.decompress(path.read_bytes()))
        assert n['route']==sha(path) and r['actions'][:n['old_stop']]==d['inputs'] and len(r['actions'])==n['steps']>n['old_stop']
        assert n['incomplete']==r['incomplete_action_sets']==0 and r['determinism']['matched'] and r['determinism']['repeat_trace_sha256']==r['trace_sha256']
        assert r['seed']==d['job']['seed'] and r['strategy']==d['job']['strategy'] and r['process_rng']['process_initial_words']==d['job']['process_rng']['initial_words']
        for branch in ('card','bowl'):
            orig=root/f'ORIGINAL_{i}_{branch}.json';o=read(orig);c=read(root/f'PAIRED_{i}_{branch}.json')
            assert o['status']=='settled' and o['source']==GAME and o['event'][-1]['page']=='NONE' and o['event'][-1]['cmd'].startswith('play ')
            assert o['input']==sha(src) and c['original_sha256']==sha(orig) and c['signature']==n['signature']
            assert c['matched'] and c['first'] is None and all(x['matched'] and x['original']==x['candidate'] for x in c['checks'])
            if any(d['purses']):
                returned,=[w['gold'] for w in o['rows'][0]['rewards'] if w['reward_type']=='STOLEN_GOLD']
                assert returned==sum(d['purses'])
            count+=len(c['checks']);runs+=1
        rows.append({k:n[k] for k in ('index','old_stop','steps','floor','end','gaps','incomplete')})
    assert len(sigs)==1
    return dict(signature=sigs.pop(),original_sha256=GAME,controlled_original_wins=runs,comparisons=count,
                recovered_purse_cases=3,old_stops_crossed=len(CASES),losses=sum(r['end']=='loss' for r in rows),
                later_stops=sum(r['end']=='unsupported' for r in rows),rows=rows)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--evidence',type=Path,default=Path(__file__).resolve().parent)
    print(json.dumps(verify(p.parse_args().evidence),indent=2,ensure_ascii=False))
