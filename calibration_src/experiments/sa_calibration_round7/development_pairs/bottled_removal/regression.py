import json
from ...late_shops.courier.training import campaign,admission
from . import edition,session,verify

def run():
    j,old=verify.inputs()
    idx,data=campaign.worker(j,edition.__name__,2000)
    row=json.loads(data);admission.check_process(row,j)
    assert idx==j['index'] and row['actions'][:len(old)]==old and row['determinism']['matched']
    assert row['reason']=='loss' and not row['action_gap_counts'] and not row['semantic_counts']
    keys=('actions','reason','page','engine_floor','determinism','semantic_counts','action_gap_counts','process_rng')
    verify.source.campaign.write(session.HERE/'ROUTE.json',dict(job=j,previous_inputs=len(old),current_edition=edition.interface_signature().state_sha256,
                  **{k:row[k] for k in keys}))
    print(len(row['actions']),row['reason'],row['engine_floor'])
if __name__=='__main__':run()
