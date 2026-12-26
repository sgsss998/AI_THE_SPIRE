from pathlib import Path
import argparse,gzip,hashlib,json
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def run(folder):
    total=0;cases=[];sigs=set()
    for i in (2571,5522):
        p=folder/f'INPUT_{i}.json';o=folder/f'ORIGINAL_{i}_claims.json';c=read(folder/f'PAIRED_{i}_claims.json');n=read(folder/f'NATURAL_{i}.json')
        g=read(o);inp=read(p);trail=folder/f'ROUTE_{i}.json.gz';r=json.loads(gzip.decompress(trail.read_bytes()))
        assert n['signature']==c['signature'] and n['end']=='loss' and n['incomplete']==0
        assert sha(trail)==n['route'] and r['determinism']['matched'] and r['determinism']['repeat_trace_sha256']==r['trace_sha256']
        assert r['actions'][:n['old_stop']]==inp['inputs'] and len(r['actions'])==n['steps']>n['old_stop']
        assert r['strategy']==inp['job']['strategy'] and r['seed']==inp['job']['seed'] and r['process_rng']['process_initial_words']==inp['job']['process_rng']['initial_words']
        assert g['input']==sha(p) and c['original']==sha(o) and g['status']=='settled'
        assert g['source']=='880ca5646d02065a061bbbdf7cc106dc1443d5afc6b9560f512486b098fd627b' and g['event'][-1]['cmd']=='play 1'
        assert c['matched'] and c['first'] is None and c['ended_on_record'] and all(x['equal'] and x['got']==x['want'] for x in c['checks'])
        total+=len(c['checks']);sigs.add(n['signature']);cases.append({k:n[k] for k in ('index','old_stop','steps','floor','end','incomplete')})
    assert len(sigs)==1
    return dict(signature=sigs.pop(),controlled_original_wins=2,matching_comparisons=total,losses=2,cases=cases)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--evidence',type=Path,default=Path(__file__).resolve().parent)
    print(json.dumps(run(p.parse_args().evidence),indent=2))
