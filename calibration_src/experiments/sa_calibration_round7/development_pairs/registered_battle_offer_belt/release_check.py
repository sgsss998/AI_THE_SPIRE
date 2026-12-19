"""Independently verify the exported package from its repository paths using the standard library."""
from hashlib import sha256
from pathlib import Path
import json
HERE=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_bytes())
def sha(p):return sha256(p.read_bytes()).hexdigest()
def verify():
    result=read(HERE/'RESULT.json');m=read(HERE/'FILES.json');sig=result['signature'];d=HERE/'replays'/sig
    assert sha(HERE/'FILES.json')==result['manifest'] and result['parent']==m['parent'] and m['signature']==sig
    assert len(m['native'])==40 and len(m['routes'])==4 and result['primary_branches']==33 and result['wait_branches']==5
    for group in ('implementation','tests'):
        for path,h in m[group].items():assert sha(HERE/path)==h
    fields={'case':'CASE_{}.json','gym':'GYM_{}.json','natural':'NATURAL_{}.json','route':'ROUTE_{}.json.gz'}
    for i,r in m['routes'].items():
        for k,template in fields.items():assert sha((HERE if k=='case' else d)/template.format(i))==r[k]
    count=0
    for name,r in m['native'].items():
        p=HERE/name;q=d/('PAIR_'+name);data=read(p);pair=read(q)
        assert sha(p)==r['raw']==pair['original'] and r['paired']==sha(q) and pair['signature']==sig
        assert data['source']==m['retail'] and data['status']=='settled' and data['rows'][-1]['command']=='stop'
        assert len(data['rows'])==len(pair['records'])==r['states'];count+=r['states']
    assert sha(d/'FOCUSED_GYM.json')==m['targeted_gym'] and len(read(d/'FOCUSED_GYM.json')['probes'])==8
    assert count==result['original_states'] and sha(d/'CONTROLS.json')==m['negative'] and sha(HERE/'SUPERSEDED.json')==m['superseded']
    print(f"{result['firsts']} original first menus, {len(m['native'])} retail branches, {count} decision states, {result['clean_games']} full games")
if __name__=='__main__':verify()
