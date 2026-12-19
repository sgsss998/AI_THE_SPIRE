import json
from . import classify,edition
from .verify import CASES
from ...late_shops.courier.training import admission,campaign

def run():
    routes=[]
    for i in CASES:
        case=classify.campaign.read(classify.HERE/f'case-{i}.json');j=case['job']
        _,output=campaign.worker(j,edition.__name__,2000)
        row=json.loads(output);admission.check_process(row,j)
        assert row['determinism']['matched']
        assert row['actions'][:len(case['actions'])]==case['actions'] and len(row['actions'])>len(case['actions'])
        routes.append(dict(index=i,seed=j['seed'],strategy=j['strategy'],original_inputs=len(case['actions']),
                          inputs=row['actions'],floor=row['engine_floor'],reason=row['reason'],page=row['page'],
                          partial=row['incomplete_action_sets'],gaps=row['action_gap_counts'],semantic_counts=row['semantic_counts'],
                          repeat=row['determinism'],rng=row['process_rng']))
        print(i,row['reason'],row['engine_floor'],len(row['actions']),row['action_gap_counts'],flush=True)
    classify.campaign.write(classify.HERE/'ROUTES.json',dict(signature=edition.interface_signature().state_sha256,cases=routes))
if __name__=='__main__':run()
