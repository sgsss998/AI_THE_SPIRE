"""Replay the original registered strategies from floor zero, with their supplied process streams."""
import json
from ..joint_discovery_replay import campaign as registered
from ..reward_recheck.survey import observe
from . import edition, source

def run(i):
    old=source.retained(i);job=old['job']
    index,blob=registered.run_job(job,edition.__name__,2000);row=json.loads(blob)
    assert index==i and row['determinism']['matched'] and row['actions'][:len(old['actions'])]==old['actions']
    e,s,f=source.replay(edition,job,row['actions'])
    out=dict(index=i,job=job,signature=edition.interface_signature().state_sha256,old_stop=old['packet'],old_steps=len(old['actions']),
             actions=row['actions'],old_floor=old['floor'],floor=row['engine_floor'],reason=row['reason'],trace=row['trace_sha256'],
             repeat=row['determinism'],process=row['audited_process_sha256'],partial=row['incomplete_action_sets'],semantics=row['semantic_counts'],
             first_issue=row['first_issue'],stop=row.get('stop'),exception=row.get('exception'),cause=row['cause'],
             final_page=f.page,health=f.state.vector[:3],packet=e._raw.packet_sha256,final=observe(e,f))
    source.campaign.write(source.HERE/f'NATURAL_{i}.json',out)
    print(i,len(row['actions']),row['reason'],out['floor'],out['partial'],out['semantics'],flush=True)
if __name__=='__main__':
    for i in (5965,7039):run(i)
