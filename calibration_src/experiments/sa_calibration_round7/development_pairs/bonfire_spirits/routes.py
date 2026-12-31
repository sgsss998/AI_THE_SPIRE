from . import edition,sources
from ...late_shops.courier.training import campaign,admission
import json

def run():
    cases=[]
    for index,job,inputs in sources.cases():
        _,body=campaign.worker(job,edition.__name__,1800)
        row=json.loads(body);admission.check_process(row,job)
        assert row['determinism']['matched'] and row['actions'][:len(inputs)]==inputs and len(row['actions'])>len(inputs)
        cases.append(dict(index=index,seed=job['seed'],prefix_length=len(inputs),actions=row['actions'],reason=row['reason'],
                          floor=row['engine_floor'],page=row['page'],gaps=row['action_gap_counts'],partial=row['incomplete_action_sets'],
                          semantic=row['semantic_counts'],rng=row['process_rng'],repeat=row['determinism']))
        print(index,row['reason'],row['engine_floor'],len(row['actions']),row['action_gap_counts'],flush=True)
    sources.campaign.write(sources.HERE/'ROUTES.json',dict(signature=edition.interface_signature().state_sha256,cases=cases))
if __name__=='__main__':run()
