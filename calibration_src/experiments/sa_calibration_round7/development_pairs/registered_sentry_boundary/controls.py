"""Replay a different lethal Dash and another Sentry boundary through both editions."""
import json
from ..development_census import census
from ..registered_unified_candidate import campaign as baseline, edition as original
from . import campaign, edition

def mismatch(a,b,path=()):
    if isinstance(a,dict) and isinstance(b,dict) and a.keys()==b.keys():
        return [entry for key in a for entry in mismatch(a[key],b[key],(*path,key))]
    return [] if a==b else [dict(path=path, before=a, after=b)]

def run():
    manifest = census.FOLDER/'manifest.json'
    assert campaign.files.sha(manifest)==census.MANIFEST
    jobs=campaign.files.read(manifest)['jobs']
    results=[]
    for index in (2571,5103):
        job=jobs[index]
        pair=[]
        for engine in (baseline,campaign):
            i,data=engine.worker(job,engine.DEFAULT,2000)
            row=json.loads(data)
            assert i==index and row['determinism']['matched'] and engine.receipt(row,job)==row['audited_process_sha256']
            pair.append(row)
        old,new=pair
        keys=('actions','reason','cause','page','engine_floor','first_partial','first_semantic')
        differences=[d for key in keys for d in mismatch(old[key],new[key],(key,))]
        results.append(dict(index=index,seed=job['seed'],steps=len(new['actions']),reason=new['reason'],
                            cause=new['cause'],floor=new['engine_floor'],differences=differences))
    report=dict(before=original.interface_signature().state_sha256,after=edition.interface_signature().state_sha256,
                original_registration=census.MANIFEST,cases=results)
    campaign.files.write(campaign.HERE/'CONTROLS.json',report)
    print([(r['index'],r['reason'],[d['path'] for d in r['differences']]) for r in results],flush=True)

if __name__=='__main__':
    run()
