"""Validate the genuine boss chest, curse confirmation, gifts, bottle binding and natural history."""
import argparse,gzip,hashlib,json
from pathlib import Path
GAME='880ca5646d02065a061bbbdf7cc106dc1443d5afc6b9560f512486b098fd627b'
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def verify(root):
    outcomes=[];count=0
    for i in (9102,):
        inp=root/f'INPUT_{i}.json';d=read(inp);n=read(root/f'NATURAL_{i}.json')
        path=root/f'ROUTE_{i}.json.gz';tr=json.loads(gzip.decompress(path.read_bytes()))
        assert sha(path)==n['route'] and tr['actions'][:n['old_stop']]==d['inputs'] and n['old_stop']==len(d['inputs'])
        assert len(tr['actions'])==n['steps']>n['old_stop'] and tr['determinism']['matched']
        assert tr['trace_sha256']==tr['determinism']['repeat_trace_sha256'] and tr['seed']==d['job']['seed'] and tr['strategy']==d['job']['strategy']
        assert tr['process_rng']['process_initial_words']==d['job']['process_rng']['initial_words']
        outcomes.append({k:n[k] for k in ('index','seed','signature','old_stop','steps','floor','end','gaps','incomplete')})
        for plan in ('all','skip'):
            orig=root/f'ORIGINAL_{i}_{plan}.json';o=read(orig);p=read(root/f'PAIRED_{i}_{plan}.json')
            assert o['input']==sha(inp) and o['source']==GAME and o['status']=='settled' and p['input']==sha(orig)
            rows=o['rows'];assert rows[0]['label']=='bell' and rows[-1]['screen']=='MAP' and rows[-1]['act']==2
            assert all(x['bottled']==[] for x in rows)
            curse=next(x for x in rows if x.get('label')=='curse');assert [a[0] for a in curse['grid']]==['CurseOfTheBell']
            gift=next(x for x in rows if x['screen']=='COMBAT_REWARD' and len(x['shelf'])==3)
            collected=[x['label'].replace('take ','') for x in rows if x.get('label','').startswith('take ')]
            assert collected==([gift['shelf'][j][0] for j in (2,0,1)] if plan=='all' else [])
            assert [x[0] for x in gift['shelf']]==['Strawberry','Letter Opener','Dead Branch']
            assert len(gift['belt'])==4 and gift['belt'][0][0]=='FairyPotion'
            if plan=='all':
                acquired=next(k for k,x in enumerate(rows) if x.get('label')=='take Strawberry')
                assert [b-a for a,b in zip(rows[acquired]['stats'][:2],rows[acquired+1]['stats'][:2])]==[7,7]
            assert p['signature']==n['signature'] and p['first'] is None and p['matched'] and all(x['equal'] and x['original']==x['observed'] for x in p['checks'])
            assert sum(x['label']=='bottled skill identity at physical deck slot' for x in p['checks'])==len(rows)
            count+=len(p['checks'])
    assert len({n['signature'] for n in outcomes})==1
    return dict(signature=outcomes[0]['signature'],original_game=GAME,original_chests=2,comparisons=count,routes=outcomes)
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--evidence',type=Path,default=Path(__file__).resolve().parent)
    print(json.dumps(verify(parser.parse_args().evidence),indent=2))
