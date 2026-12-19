"""Replay the original branch directly when the fixed strategy chooses an earlier new action."""
from concurrent.futures import ProcessPoolExecutor
from . import cohort_audit as audit,edition
from ..registered_inventory_controls import edition as earlier
from ..following_combat.capture import replay,step,legal
from ...episode import snapshot


def measure(spec):
    job,actions,limit,ix,chosen,old=spec
    _,past,prev=replay(earlier,job,actions[:ix]);_,session,current=replay(edition,job,actions[:ix])
    first=dict(step=ix,old_action=actions[ix],new_action=chosen,earlier=snapshot(prev),candidate=snapshot(current))
    assert first['old_action']!=chosen and chosen in legal(current)
    visited=ix
    for action in actions[ix:limit]:
        if action not in legal(current):break
        current=step(session,current,action);visited+=1
    frame=snapshot(current)
    return dict(index=job['index'],old_first=limit,old_source=old,divergence=first,original_actions_replayed=visited,
                reached_historical_problem=visited==limit,on_original_path=frame)


def run():
    a=audit.files.read(audit.HERE/'AUDIT_367.json');root=audit.HERE/'cohort'/a['signature']/a['runner'];data=audit.files.read(root/'RESULT_0_of_1.json')
    benchmark={x['index']:x for x in data['rows']};jobs=[]
    for job,_,actions,_,_ in audit.batch.registered_tasks(a['signature'],root):
        idx=job['index'];r=benchmark[idx];ix=r['old_prefix']
        if r['flags']:continue
        src=audit.batch.census.FOLDER/f'shard-{idx//100:04}.jsonl.gz'
        import gzip,json
        with gzip.open(src,'rt') as stream:original=json.loads(next(line for j,line in enumerate(stream) if j==idx%100))
        limit=audit.first(original)[0]
        if ix>=limit:continue
        pack=audit.load_route(root/'routes'/f'{idx:04}.json.gz')['row'];chosen=pack['actions'][ix] if ix<len(pack['actions']) else None
        jobs.append((job,actions,limit,ix,chosen,original['trace_sha256']))
    assert len(jobs)==a['clean_prefix_comparison']['changed_before_original_problem']
    with ProcessPoolExecutor(2) as pool:rows=list(pool.map(measure,jobs))
    out=dict(signature=a['signature'],audit=audit.files.sha(audit.HERE/'AUDIT_367.json'),earlier=earlier.interface_signature().state_sha256,rows=rows)
    audit.files.write(audit.HERE/'EARLIER_BRANCHES.json',out)
    print([(r['index'],r['divergence']['step'],r['old_first'],r['original_actions_replayed'],r['on_original_path']['gaps']) for r in rows],flush=True)

if __name__=='__main__':run()
