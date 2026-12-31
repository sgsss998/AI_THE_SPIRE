"""Check the elite relic, card and Singing Bowl acquisitions and full deterministic public-policy routes."""
import argparse,gzip,hashlib,json
from pathlib import Path
GAME='880ca5646d02065a061bbbdf7cc106dc1443d5afc6b9560f512486b098fd627b'
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def routes(root,i,data):
    out=read(root/f'NATURAL_{i}.json');p=root/f'ROUTE_{i}.json.gz'
    trajectory=json.loads(gzip.decompress(p.read_bytes()))
    assert out['route']==sha(p) and trajectory['actions'][:out['old_stop']]==data['inputs']
    assert len(trajectory['actions'])==out['steps']>out['old_stop']==len(data['inputs'])
    assert trajectory['determinism']['matched'] and trajectory['determinism']['repeat_trace_sha256']==trajectory['trace_sha256']
    assert trajectory['process_rng']['process_initial_words']==data['job']['process_rng']['initial_words']
    assert trajectory['seed']==data['job']['seed'] and trajectory['strategy']==data['job']['strategy']
    return {k:out[k] for k in ('index','seed','signature','old_stop','steps','floor','end','gaps','incomplete')}
def verify(root):
    outcomes=[];count=0
    for i in (1750,4925,9163):
        inp=root/f'INPUT_{i}.json';d=read(inp);n=routes(root,i,d);outcomes.append(n)
        for order in ('bowl','card'):
            orig=root/f'ORIGINAL_{i}_{order}.json';o=read(orig);p=read(root/f'PAIRED_{i}_{order}.json')
            assert o['source']==GAME and o['status']=='settled' and o['input']==sha(inp) and o['event'][0]['cmd']=='play 1'
            assert p['original']==sha(orig) and p['signature']==n['signature'] and p['first'] is None and p['matched']
            assert all(x['equal'] and x['want']==x['got'] for x in p['checks'])
            rows=o['rows'];display=[x['relic']['id'] for x in rows[0]['rewards'] if x['reward_type']=='RELIC']
            claimed=[x['label'][6:] for x in rows if str(x.get('label','')).startswith('relic:')]
            assert display==claimed==d['drops'] and len(display)==1
            assert sum(x['stage']=='all decision buttons' for x in p['checks'])==len(rows)
            assert any(r['screen']=='CARD_REWARD' and r['bowl'] for r in rows)
            if order=='bowl':
                assert rows[-1]['hp']==rows[0]['hp']+2 and rows[-1]['max_hp']==rows[0]['max_hp']+2
                assert rows[-1]['deck']==rows[0]['deck']
            else:
                new_card=next(r for r in rows if r.get('label')=='take1')['cards'][1]
                assert rows[-1]['deck'][-1][:2]==new_card[:2] and rows[-1]['hp']==rows[0]['hp']
            count+=len(p['checks'])
    assert len({n['signature'] for n in outcomes})==1
    return dict(signature=outcomes[0]['signature'],original_game=GAME,original_wins=6,comparisons=count,routes=outcomes)
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--evidence',type=Path,default=Path(__file__).resolve().parent)
    print(json.dumps(verify(parser.parse_args().evidence),indent=2))
