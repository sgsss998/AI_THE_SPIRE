"""Run each original natural job twice on the complete edition, matching its independent process state."""
import json
from . import capture, speed_edition
from ...late_shops.courier.training import admission, campaign


def run():
    rows=[]
    for case in sorted(capture.HERE.glob('[0-9]*.json')):
        old=capture.campaign.read(case)
        job=old['job']
        _,data=campaign.worker(job,speed_edition.__name__,2000)
        row=json.loads(data)
        admission.check_process(row,job)
        assert row['determinism']['matched'] and row['reason']=='loss' and not row['semantic_counts'] and not row['incomplete_action_sets']
        assert row['actions'][:len(old['actions'])]==old['actions']
        rows.append(dict(seed=job['seed'],source_actions=len(old['actions']),steps=len(row['actions']),floor=row['engine_floor'],
                         reason=row['reason'],partial=row['incomplete_action_sets'],checks=row['determinism'],semantic_counts=row['semantic_counts'],
                         process=row['process_rng'],actions=row['actions']))
    capture.campaign.write(capture.HERE/'FINAL_ROUTES.json',dict(signature=speed_edition.interface_signature().state_sha256,rows=rows))
    for r in rows:print(r['seed'],r['floor'],r['steps'],r['partial'])

if __name__=='__main__':
    run()
