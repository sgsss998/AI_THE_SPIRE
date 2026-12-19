"""Check the exported event evidence with the Python standard library."""
from hashlib import sha256
from pathlib import Path
import json
HERE=Path(__file__).resolve().parent
def read(path):return json.loads(path.read_bytes())
def digest(path):return sha256(path.read_bytes()).hexdigest()
def verify():
    result=read(HERE/'RESULT.json');files=read(HERE/'FILES.json');sig=result['signature'];d=HERE/'replays'/sig
    assert files['signature']==sig and digest(HERE/'FILES.json')==result['manifest']
    assert len(files['routes'])==10 and len(files['retail_trials'])==15
    for name,record in files['retail_trials'].items():
        p=HERE/name;q=d/name.replace('ORIGINAL','PAIRED');r=read(p);t=read(q)
        assert r['status']=='settled' and r['source']==files['retail'] and r['rows'][-1]['screen']=='MAP'
        assert t['signature']==sig and t['original']==record['raw']==digest(p) and digest(q)==record['paired']
        assert r['case']==files['routes'][str(r['index'])]['case']
    for i,e in files['routes'].items():
        for k,n in [('case',HERE/f'CASE_{i}.json'),('route',d/f'ROUTE_{i}.json.gz'),('natural',d/f'NATURAL_{i}.json'),('gym',d/f'GYM_{i}.json')]:assert digest(n)==e[k]
    for k,v in files['observations'].items():assert digest(HERE/k)==v
    assert digest(d/'CONTROLS.json')==files['checks']
    return dict(firsts=result['firsts'],retail=len(files['retail_trials']),clean=result['clean_public_games'],other_stops=result['later_stops'])
if __name__=='__main__':print(verify())
