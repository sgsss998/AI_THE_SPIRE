from . import survey,edition
from ...late_shops.courier.training import campaign,admission
from pathlib import Path
import json

def one(i):
    case=survey.campaign.read(survey.HERE/'cases'/f'{i}.json')
    job=case['job'];_,out=campaign.worker(job,edition.__name__,2000)
    row=json.loads(out);admission.check_process(row,job)
    assert row['determinism']['matched']
    result=dict(index=i,seed=job['seed'],strategy=job['strategy'],old_floor=case['floor'],old_inputs=len(case['prefix']),
                old_prefix_preserved=row['actions'][:len(case['prefix'])]==case['prefix'],inputs=row['actions'],floor=row['engine_floor'],
                page=row['page'],cause=row['cause'],reason=row['reason'],partial=row['incomplete_action_sets'],semantic=row['semantic_counts'],
                determinism=row['determinism'],process=row['process_rng'])
    print(i,result['reason'],result['floor'],len(result['inputs']),result['old_prefix_preserved'],flush=True)
    return result
if __name__=='__main__':
    groups=survey.campaign.read(survey.HERE/'GROUPS.json')
    cases=next(g['indices'] for g in groups['groups'] if g['cause']=='pending_discard')
    rows=[one(i) for i in cases]
    survey.campaign.write(survey.HERE/'ROUTES.json',dict(signature=edition.interface_signature().state_sha256,cases=rows))
