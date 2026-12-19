import json
from .position import HERE,campaign,position
from . import edition
from ..v77 import campaign as audited
from ..following_combat.capture import replay
from ..matching_inventory.handoff import snapshot

def run():
    source=campaign.read(position.MATCH/'followup/6585.json');prior=campaign.read(position.HERE/'NATURAL.json')['actions']
    i,serialized=audited.worker(source['job'],edition.__name__,2000)
    row=json.loads(serialized);actions=row['actions'];assert i==6585 and actions[:len(prior)]==prior and row['determinism']['matched']
    campaign.write(HERE/'NATURAL.json',dict(index=i,seed=row['seed'],signature=edition.interface_signature().state_sha256,
        actions=actions,prior_checked=len(prior),trace=row['trace_sha256'],determinism=row['determinism'],cause=row['cause'],
        ending=row['reason'],floor=row['engine_floor'],first_partial=row.get('first_partial'),semantic=row.get('first_semantic_issue'),
        process_rng=row['process_rng']))
    e,s,f=replay(edition,source['job'],actions);campaign.write(HERE/'ENDING.json',snapshot(e,f))
    print(len(actions),row['reason'],row['engine_floor'],row['cause'],row.get('first_semantic_issue'),row.get('first_partial'))
if __name__=='__main__':run()
