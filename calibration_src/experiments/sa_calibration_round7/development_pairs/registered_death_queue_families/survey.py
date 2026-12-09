"""Join the current 367 first failures to exact actions, actors and prior causal receipts."""
from pathlib import Path
import gzip,json
from collections import Counter
from ..registered_death_lifecycle import survey as old
from ..registered_family_candidate import campaign as signed
d=old.campaign
HERE=Path(__file__).resolve().parent
def inventory():
    audit=d.read(old.NEW/'AUDIT_367.json');rows=[]
    for path in sorted((old.NEW/'cohort'/audit['signature']/audit['runner']/'routes').glob('*.json.gz')):
        obj=json.loads(gzip.decompress(path.read_bytes()));r=obj['row'];identity=obj['identity']
        stop=r.get('stop') or {};p=r['first_partial'] or {}
        if p.get('after',{}).get('gaps')!=[old.GAP] or r.get('cause')!=[old.GAP] or (r['first_semantic'] and r['first_semantic']['step']<=p['step']):continue
        assert identity['signature']==audit['signature'] and signed.receipt(r,identity['job'])==r['audited_process_sha256']
        pair=[old.snapshot(dict(stop[k]['state_nonzero'])) for k in ('before','after')]
        a,b=pair;action=stop['action'];gone=[m['id'] for m,n in zip(a['actors'],b['actors']) if m['hp']>0 and n['hp']<=0]
        oldids=[m['id'] for m in a['actors']];newids=[m['id'] for m in b['actors']]
        sec='split' if oldids!=newids else 'new_dead' if gone else 'dead_existing'
        rows.append(dict(index=identity['job']['index'],job=identity['job'],n=len(r['actions']),kind=sec,action=action,card=a['hand'][action%10] if action<60 else None,death=gone,
                         old=a,new=b,before=stop['before']['page'],after=stop['after']['page'],route=d.sha(path),path=str(path.relative_to(old.NEW))))
    assert len(rows)==48,len(rows)
    d.write(HERE/'SOURCE_48.json',dict(signature=audit['signature'],cases=rows))
    for c in rows:print(c['index'],c['kind'],c['action'],c['card'] or '',[z['id'] for z in c['old']['actors']],c['death'],c['before'],c['after'],c['old']['held'])
if __name__=='__main__':inventory()
