from pathlib import Path
import gzip,json
from . import routes,candidate,provenance
def run():
    h=routes.HERE;d=routes.campaign.files
    summary=[];neg=[]
    for i in provenance.POSITIVES:
        results={}
        for k in ('d28','b77','fixed'):
            sig=routes.EDITIONS[k].interface_signature().state_sha256
            p=h/'routes'/sig/f'{i:04}.json';r=d.read(p);raw=json.load(gzip.open(p.with_name(p.stem+'.json.gz')))
            assert r['route']==d.sha(p.with_name(p.stem+'.json.gz')) and r['signature']==sig
            results[k]=r,raw
        d28,b77,fixed=[results[k][1] for k in ('d28','b77','fixed')]
        assert d28['reason']=='step_error' and d28['cause']==['RuntimeError: Physical death differs from its independent clone']
        assert fixed['actions']==b77['actions'] and (fixed['reason'],b77['reason'])==('loss','loss')
        assert not fixed['first_partial'] and not fixed['first_semantic'] and fixed['engine_floor']==b77['engine_floor']
        assert fixed['actions'][:len(d28['actions'])]==d28['actions'] and fixed['actions'][len(d28['actions'])]==d28['stop']['action']
        p=h/f'EFFECT_{i}.json';proof=d.read(p);j=proof['legacy_owns'];assert j is not None and len(proof['original_comparisons'])==3
        assert proof['raw_after'][j]['block']>0 and proof['actual_after'][j]['block']==0 and 'CHOKED' not in proof['actual_after'][j]['powers']
        summary.append(dict(index=i,runs={k:x[0] for k,x in results.items()},proof=d.sha(p),original=proof['original_hash'],raw_block=proof['raw_after'][j]['block']))
    for i in provenance.CONTROLS:
        p=h/f'EFFECT_{i}.json';proof=d.read(p);assert proof['legacy_owns'] is None and proof['potential_writes']
        k=routes.EDITIONS['fixed'].interface_signature().state_sha256;q=h/'routes'/k/f'{i:04}.json';r=d.read(q)
        _,old,historical=routes.source(i,routes.wrong);now=json.load(gzip.open(q.with_name(q.stem+'.json.gz')))
        assert r['route']==d.sha(q.with_name(q.stem+'.json.gz')) and old['actions']==now['actions'] and old['reason']==now['reason'] and r['reason']!='step_error'
        neg.append(dict(index=i,comparison=d.sha(p),same_d28_actions=len(now['actions']),route=r['route']))
    sig=candidate.interface_signature().state_sha256
    d.write(h/'AUDIT.json',dict(signature=sig,replaces='registered_death_queue_families.candidate.wrap',positive=summary,controls=neg))
    d.write(h/'FILES.json',{str(p.relative_to(h)):d.sha(p) for p in sorted(h.rglob('*')) if p.is_file() and '__pycache__' not in p.parts and p.name!='FILES.json'})
    print(sig,len(summary),len(neg))
if __name__=='__main__':run()
