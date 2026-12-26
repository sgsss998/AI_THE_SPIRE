"""Read the original event and its matched model traces, including later stops on complete fixed-policy jobs."""
from pathlib import Path
import argparse,gzip,hashlib,json
CASES=(1750,1998,2618,4236,5619,5976,6199,9260)
GAME='880ca5646d02065a061bbbdf7cc106dc1443d5afc6b9560f512486b098fd627b'
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def validate(root):
    runs=0;stages=0;rows=[];sigs=set()
    for i in CASES:
        src=root/f'INPUT_{i}.json';inp=read(src);n=read(root/f'NATURAL_{i}.json');sigs.add(n['signature'])
        trail=root/f'ROUTE_{i}.json.gz';raw=json.loads(gzip.decompress(trail.read_bytes()))
        assert n['route']==sha(trail) and raw['actions'][:n['old_stop']]==inp['inputs']
        assert raw['determinism']['matched'] and raw['determinism']['repeat_trace_sha256']==raw['trace_sha256']
        assert raw['strategy']==inp['job']['strategy'] and raw['seed']==inp['job']['seed']
        assert raw['process_rng']['process_initial_words']==inp['job']['process_rng']['initial_words']
        assert len(raw['actions'])==n['steps']>len(inp['inputs'])
        for branch in ['generation','claims']+(['bowl'] if i==1750 else []):
            p=root/f'ORIGINAL_{i}_{branch}.json';o=read(p);pair=read(root/f'PAIRED_{i}_{branch}.json')
            assert o['source']==GAME and o['status']=='settled' and o['input']==sha(src)
            assert o['event'][0]['page']=='EVENT' and len([x for x in o['event'] if x['page']=='EVENT'])>=2
            last=o['event'][-1]
            assert last['page']=='NONE'
            if i==9260:
                assert last['cmd']=='end' and last['enemy_hp']==5 and last['poison']==6 and o['finish']==sha(root/'FINISH_9260.json')
                control=read(root/f'CONTROL_PAIRED_9260_{branch}.json')
                assert not control['matched'] and control['first']['stage']=='relics'
                assert control['original_sha256']==sha(root/f'CONTROL_ORIGINAL_9260_{branch}.json')
            else:assert last['cmd'].startswith('play ')
            assert pair['signature']==n['signature'] and pair['original_sha256']==sha(p)
            assert pair['matched'] and pair['first'] is None and all(x['matched'] and x['original']==x['candidate'] for x in pair['checks'])
            stages+=len(pair['checks']);runs+=1
        rows.append({k:n[k] for k in ('index','old_stop','steps','end','floor','incomplete','gaps')})
    neg=read(root/'NEGATIVE.json')
    assert len(sigs)==1 and neg['signature'] in sigs and len(set(neg['rejected']))==9
    return dict(signature=sigs.pop(),original_sha256=GAME,controlled_original_wins=runs,comparisons=stages,additional_wrong_finisher_controls=2,rejected_corruptions=9,
                old_stops_crossed=len(rows),losses=sum(x['end']=='loss' for x in rows),later_stops=sum(x['end']=='unsupported' for x in rows),
                incomplete=sum(x['incomplete'] for x in rows),rows=rows)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--evidence',type=Path,default=Path(__file__).resolve().parent)
    print(json.dumps(validate(p.parse_args().evidence),indent=2,ensure_ascii=False))
