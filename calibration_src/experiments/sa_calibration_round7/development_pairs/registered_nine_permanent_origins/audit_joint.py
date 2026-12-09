"""Independently verify all five publication lists, the public first stops and both copies of each complete replay."""
from hashlib import sha256
from pathlib import Path
import gzip,json
ROOT=Path(__file__).resolve().parent
ROUND=ROOT.parents[1]
PRIMARY=(2687,4760,6199,6831,7054,8288,9627,9734,9980)
def read(p):return json.loads(p.read_bytes())
def sha(p):return sha256(p.read_bytes()).hexdigest()
def write(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
def run():
    evidence={};parts={}
    for name in ('FORGE','BONFIRE','ASTRO','AUGMENT','DUPLICATE'):
        p=ROOT/f'PUBLISH_{name}.json';data=read(p)
        for file,signature in data['files'].items():
            path=(ROUND/file).resolve();assert path.is_relative_to(ROUND) and sha(path)==signature
            bytes_=gzip.decompress(path.read_bytes()) if path.suffix=='.gz' else path.read_bytes()
            assert b'/Users/' not in bytes_ and b'/private/tmp/' not in bytes_
        parts[name]={'manifest':p.name,'sha256':sha(p),'single_rule_signature':data['signature']};evidence[p.name]=sha(p)
    joint=read(ROOT/'PUBLISH_DUPLICATE.json')['combined'];d=ROOT/'replays'/joint
    negatives=read(ROOT/'NEGATIVES.json');assert negatives['signature']==joint and {q['index'] for q in negatives['rows']}==set(PRIMARY) and negatives['count']==63
    rows=[]
    for i in PRIMARY:
        g=d/f'GYM_{i}.json';nat=d/f'NATURAL_{i}.json';route=d/f'ROUTE_{i}.json.gz';c=read(ROOT/f'CASE_{i}.json');n=read(nat);gym=read(g);r=json.loads(gzip.decompress(route.read_bytes()))
        assert n['signature']==gym['signature']==joint and gym['route']==n['route']==sha(route) and r['determinism']['matched']
        assert n['original']==gym['source']==c['source'] and n['first_gaps']==[] and n['first'] and not n['counts'] and gym['retained_prefix']==c['step']
        assert gym['separate_original']!=n['same_old_prefix']
        if gym['ending']:assert n['reason']==gym['ending'] and gym['steps']==n['steps'] and not gym['later_stop']
        else:assert gym['steps']==gym['later_stop']['step']>c['step'] and n['first_partial']['step']==gym['steps']
        rows.append(dict(index=i,frozen_prefix=c['step'],all_initial_controls=n['first'],same_scheduled_prefix=n['same_old_prefix'],public_steps=gym['steps'],ending=gym['ending'],next_stop=gym['later_stop'],diagnostic_steps=n['steps'],diagnostic_reason=n['reason'],diagnostic_cause=n['cause'],receipt_count=len(gym['extra_receipts'])))
        for p in (g,nat,route):evidence[str(p.relative_to(ROOT))]=sha(p)
    for name in ('combined.py','negative.py','NEGATIVES.json','joint_runs.py','audit_joint.py','ORIGINS.json'):evidence[name]=sha(ROOT/name)
    out=ROOT/'JOINT_VERIFIED.json';write(out,dict(parent=read(ROOT/'ORIGINS.json')['parent'],signature=joint,origins=9,retail_branches=25,retail_paired_snapshots=158,astrolabe_ordered_triples=25446,augmenter_ordered_pairs=462,negative_inputs=63,terminal=sum(bool(r['ending']) for r in rows),parts=parts,rows=rows,evidence=evidence))
    print(joint,sha(out),[(r['index'],r['public_steps'],r['ending'],r['next_stop']['gaps'] if r['next_stop'] else []) for r in rows])
if __name__=='__main__':run()
