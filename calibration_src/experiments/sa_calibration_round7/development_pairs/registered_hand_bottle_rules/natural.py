"""Replay each old seed+process receipt through this edition's normal calibrated worker."""
from concurrent.futures import ProcessPoolExecutor
import gzip,json
import sys
from . import edition,geometry,source
from ..calibrated_worker import build
from ..registered_retail_convergence.coordinator import receipt

def one(c):
    i=c['index'];actions=source.route(c);path=source.HERE/f'ROUTE_{i}.json.gz'
    run=build(geometry);job=c['job'];idx,packed=run(job,edition.__name__,2000)
    row=json.loads(packed)
    assert i==idx and row['determinism']['matched'] and row['audited_process_sha256']==receipt(row,job)
    prefix=next((n for n,(a,b) in enumerate(zip(actions,row['actions'])) if a!=b),min(len(actions),len(row['actions'])))
    e,s,f=source.replay(edition,job,actions[:c['step']])
    assert prefix>=c['step']
    report=dict(index=i,task=c['after']['task'],before_gaps=c['after']['gaps'],first_menu_after=f.action_gaps,
        original_route=c['route'],old_decisions=len(actions),matching_prefix=prefix,decisions=len(row['actions']),
        stop=row['reason'],cause=row['cause'],floor=row['engine_floor'],first_partial=row['first_partial'],
        first_semantic=row['first_semantic'],counts=row['semantic_counts'],incomplete=row['incomplete_action_sets'],
        determinism=row['determinism'],process_receipt=row['audited_process_sha256'],signature=edition.interface_signature().state_sha256)
    path.write_bytes(gzip.compress(packed.encode(),mtime=0));report['output_route']=source.campaign.sha(path)
    source.campaign.write(source.HERE/f'NATURAL_{i}.json',report)
    print(i,report['first_menu_after'],prefix,len(row['actions']),row['reason'],flush=True)
    return report

if __name__=='__main__':
    cases=source.cases()
    chosen=[cases[int(i)] for i in sys.argv[1:]] if sys.argv[1:] else [c for _,c in sorted(cases.items())]
    with ProcessPoolExecutor(max_workers=2) as pool:list(pool.map(one,chosen))
