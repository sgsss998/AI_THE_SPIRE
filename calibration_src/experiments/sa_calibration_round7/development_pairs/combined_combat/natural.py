"""Replay the original 6585 development policy through natural death using the selected process."""
import json
from ..gremlin_live_targets.wide import natural as original
from . import campaign,edition
def run():
    files=campaign.files;job=files.read(original.position.MATCH/'followup/6585.json')['job']
    previous=files.read(original.HERE.parent/'NATURAL.json')
    ix,data=campaign.worker(job,edition.__name__,2000);row=json.loads(data)
    assert ix==6585 and row['determinism']['matched'] and row['actions']==previous['actions']
    assert row['reason']=='loss' and row['engine_floor']==29 and not row['semantic_counts'] and not row['first_semantic']
    assert row['model_interface']['observation']==3652
    files.write(campaign.HERE/'NATURAL.json',dict(signature=edition.interface_signature().metadata(),seed=job['seed'],reason=row['reason'],
        floor=row['engine_floor'],inputs=len(row['actions']),repeat=row['determinism'],semantic_counts=row['semantic_counts'],
        process_receipt=row['audited_process_sha256'],old_route=files.sha(original.HERE.parent/'NATURAL.json')))
if __name__=='__main__':run()
