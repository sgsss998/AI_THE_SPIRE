from concurrent.futures import ProcessPoolExecutor
import gzip,json,sys
from .. import source
from . import edition,geometry
from ...calibrated_worker import build
from ...registered_retail_convergence.coordinator import receipt

def one(c):
    job=c['job'];acts=source.route(c);i=c['index'];index,raw=build(geometry)(job,edition.__name__,2000)
    row=json.loads(raw)
    assert index==i and row['determinism']['matched'] and row['audited_process_sha256']==receipt(row,job)
    same=next((j for j,(l,r) in enumerate(zip(acts,row['actions'])) if l!=r),min(len(acts),len(row['actions'])))
    e,s,f=source.replay(edition,job,acts[:c['step']])
    path=edition.HERE/f'ROUTE_{i}.json.gz';path.write_bytes(gzip.compress(raw.encode(),mtime=0))
    result=dict(index=i,seed=job['seed'],old_steps=len(acts),decisions=len(row['actions']),matching_prefix=same,first_registered_step=c['step'],
        first_menu_gaps=list(f.action_gaps),first_menu_actions=source.legal(f),signature=edition.interface_signature().state_sha256,
        reason=row['reason'],cause=row['cause'],floor=row['engine_floor'],first_partial=row['first_partial'],first_semantic=row['first_semantic'],
        counts=row['semantic_counts'],incomplete=row['incomplete_action_sets'],original=c['route'],route=source.campaign.sha(path),receipt=row['audited_process_sha256'])
    source.campaign.write(edition.HERE/f'NATURAL_{i}.json',result)
    print(i,str(result['first_menu_gaps']),row['reason'],row['semantic_counts'],flush=True)

if __name__=='__main__':
    cases=source.cases()
    args=[cases[int(x)] for x in sys.argv[1:]] if sys.argv[1:] else list(cases.values())
    with ProcessPoolExecutor(max_workers=2) as p:list(p.map(one,args))
