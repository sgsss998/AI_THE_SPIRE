"""Verify retained original actions, per-action comparisons and complete two-pass simulator routes."""
import argparse,gzip,hashlib,json
from pathlib import Path
CASES=(2285,2744,3252,3792,4207,4785,5810,6243,8003,8895,9734)
GAME='880ca5646d02065a061bbbdf7cc106dc1443d5afc6b9560f512486b098fd627b'
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def read(path):return json.loads(path.read_bytes())
def verify(root):
    rows=[];checked=0;runs=0;signatures=set()
    for i in CASES:
        inp=root/f'INPUT_{i}.json';src=read(inp);n=read(root/f'NATURAL_{i}.json');signatures.add(n['signature'])
        path=root/f'ROUTE_{i}.json.gz';trace=json.loads(gzip.decompress(path.read_bytes()));boundary=len(src['inputs'])
        assert n['route']==sha(path) and trace['actions'][:boundary]==src['inputs']
        assert trace['determinism']['matched'] and trace['determinism']['repeat_trace_sha256']==trace['trace_sha256']
        assert trace['seed']==src['job']['seed'] and trace['strategy']==src['job']['strategy']
        assert trace['process_rng']['process_initial_words']==src['job']['process_rng']['initial_words']
        assert n['steps']==len(trace['actions'])>n['old_stop']==boundary
        assert n['end']==trace['reason'] and trace['incomplete_action_sets']==n['incomplete']==0
        for branch in ['claims']+(['generation'] if i==3252 else [])+(['key'] if i in (2285,3792) else []):
            p=root/f'ORIGINAL_{i}_{branch}.json';o=read(p);c=read(root/f'PAIRED_{i}_{branch}.json')
            assert o['source']==GAME and o['input']==sha(inp) and o['status']=='settled' and o['event'][0]['cmd']=='play 1'
            assert c['original']==sha(p) and c['signature']==n['signature'] and c['matched'] and c['ended_on_record']
            assert c['first'] is None and all(x['equal'] and x['want']==x['got'] for x in c['checks'])
            orig_drops=[r['relic']['id'] for r in o['rows'][0]['rewards'] if r['reward_type']=='RELIC']
            assert len(orig_drops)==2 and orig_drops==src['drops']
            if branch=='key':
                assert not o['rows'][0]['actual_green_key'] and all(r['actual_green_key'] for r in o['rows'][1:])
            runs+=1;checked+=len(c['checks'])
        rows.append({k:n[k] for k in ('index','seed','old_stop','steps','floor','end','gaps')})
    neg=read(root/'NEGATIVE.json')
    assert len(signatures)==1 and neg['signature'] in signatures and len(set(neg['rejected']))==7
    return dict(signature=signatures.pop(),original_sha256=GAME,original_controlled_wins=runs,comparisons=checked,
                rejected_corruptions=len(neg['rejected']),old_stops_crossed=len(rows),
                natural_losses=sum(v['end']=='loss' for v in rows),later_stops=sum(v['end']=='unsupported' for v in rows),
                rows=rows)
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--evidence',type=Path,default=Path(__file__).resolve().parent)
    print(json.dumps(verify(a.parse_args().evidence),ensure_ascii=False,indent=2))
