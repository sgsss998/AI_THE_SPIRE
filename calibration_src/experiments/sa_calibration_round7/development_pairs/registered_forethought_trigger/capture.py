"""Archive the first failed Forethought choice and the input that produced it."""
import json
from pathlib import Path
from ... import campaign
from ..registered_reward_and_descendants import edition
from ..following_combat.capture import replay,step,legal
from ..joint_death_cases.source import old,snap
from ...combat_edges.last_stops.choices import session as choices

HERE=Path(__file__).resolve().parent

def run():
    index=4249
    row,job,shard=old(index)
    actions=row['actions']
    e,s,f=replay(edition,job,actions[:-1])
    last=actions[-1]
    assert last in legal(f)
    before=snap(e,f)
    f=step(s,f,last)
    after=snap(e,f)
    assert f.page=='DELEGATED' and not legal(f) and after['selection']['task_name']=='FORETHOUGHT'
    record=dict(index=index, signature=edition.interface_signature().state_sha256, job=job, prefix=actions,
        shard=campaign.sha(shard), before=before, after=after, actual_hand=choices.cards(e))
    campaign.write(HERE/'INPUT.json',json.loads(json.dumps(record,default=dict)))
    print('last',last,'from',before['public_page'],'gap',after['gaps'],'fight',after['rows']['rows'],
        'inventory',after['relics'],after['belt'],'selection',after['selection'],flush=True)
if __name__=='__main__':
    run()
