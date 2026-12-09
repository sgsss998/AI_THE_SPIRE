import json
from . import capture,edition
from ...late_shops.courier.training import admission,campaign

def run():
    rows=[]
    for seed in capture.SEEDS:
        case=capture.campaign.read(capture.HERE/f'{seed}.json')
        job=case['job']; _,output=campaign.worker(job,edition.__name__,2000)
        row=json.loads(output)
        admission.check_process(row,job)
        assert row['determinism']['matched'] and row['actions'][:len(case['actions'])]==case['actions'] and len(row['actions'])>len(case['actions'])
        rows.append(dict(seed=seed,strategy=job['strategy'],original_inputs=len(case['actions']),inputs=row['actions'],floor=row['engine_floor'],reason=row['reason'],page=row['page'],partial=row['incomplete_action_sets'],gaps=row['action_gap_counts'],semantic_counts=row['semantic_counts'],repeat=row['determinism'],rng=row['process_rng']))
        print(seed,row['reason'],row['engine_floor'],len(row['actions']),row['action_gap_counts'],flush=True)
    capture.campaign.write(capture.HERE/'ROUTES.json',dict(signature=edition.interface_signature().state_sha256,cases=rows))
if __name__=='__main__':run()
