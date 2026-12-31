"""Check the retained seven- and nine-position source with the official wide episode harness."""
import json
from . import edition,campaign
from .archive import HERE, campaign as files
from ..position import position

def run():
    seed=files.read(position.MATCH/'followup/6585.json')['job'];prior=files.read(HERE.parent/'NATURAL.json');ix,row=campaign.worker(seed,edition.__name__,2000);row=json.loads(row)
    assert ix==6585 and row['determinism']['matched'] and row['actions']==prior['actions']
    assert row['reason']=='loss' and row['engine_floor']==29 and not row['first_semantic'] and not row['semantic_counts']
    files.write(HERE/'NATURAL.json',dict(index=ix,seed=seed['seed'],signature=edition.interface_signature().state_sha256,observations=3446,actions=224,
               natural_inputs=len(row['actions']),same_narrow_sequence=True,source_narrow_sha256=files.sha(HERE.parent/'NATURAL.json'),
               ending=row['reason'],floor=row['engine_floor'],process=row['process_rng'],audited_process_sha256=row['audited_process_sha256'],
               deterministic=row['determinism'],trace=row['trace_sha256'],first_partial=row.get('first_partial'),semantic=row['first_semantic'],semantic_counts=row['semantic_counts']))
    print(ix,len(row['actions']),row['reason'],row['engine_floor'])
if __name__=='__main__':run()
