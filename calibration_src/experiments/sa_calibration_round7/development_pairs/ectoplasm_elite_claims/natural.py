"""Run the original registered policies with exactly the same development seed and process random stream."""
import json
from ..combined_hand_and_sear import campaign as registered
from . import edition,source

def run(index):
    job,old,_shard=source.source(index)
    i,payload=registered.worker(job,edition.__name__,2000)
    after=json.loads(payload)
    actions=old['actions']
    assert i==index and after['determinism']['matched'] and after['actions'][:len(actions)]==actions
    result=dict(edition=edition.interface_signature().metadata(),job=job,original_trace=old['trace_sha256'],
                original_stop=old['exception'],old_inputs=len(actions),failed_input=old['stop']['action'],
                replayed_failed_input=after['actions'][len(actions):len(actions)+1],inputs=len(after['actions']),reason=after['reason'],
                floor=after['engine_floor'],cost=after.get('cause'),repeat=after['determinism'],trace=after['trace_sha256'],
                process=after['audited_process_sha256'],first_issue=after['first_issue'],semantic=after['semantic_counts'],
                partial=after['incomplete_action_sets'])
    assert result['replayed_failed_input']==[result['failed_input']]
    source.campaign.write(source.HERE/f'NATURAL_{index}.json',result)
    print(index,result['inputs'],result['reason'],result['floor'],result['partial'],result['semantic'],flush=True)
if __name__=='__main__':
    import sys
    for i in sys.argv[1:] or source.CASES:run(int(i))
