import json
from ..joint_discovery_replay import campaign as registered
from ..reward_recheck.survey import observe
from . import source,edition

def run():
    old=source.route();ix,blob=registered.run_job(old['job'],edition.__name__,2000);r=json.loads(blob)
    assert ix==7039 and r['determinism']['matched'] and r['actions'][:len(old['actions'])]==old['actions']
    e,s,f=source.replay(edition,old['job'],r['actions']);a=r['actions'];k=len(old['actions'])
    result=dict(seed=r['seed'],job=old['job'],previous=source.campaign.sha(source.PRIOR),signature=edition.interface_signature().state_sha256,
        inputs=a,old_steps=k,old_floor=21,original_book_action=a[k],book_and_depart=a[k:k+2],total=len(a),
        reason=r['reason'],floor=r['engine_floor'],cause=r['cause'],repeat=r['determinism'],first=r['first_issue'],trace=r['trace_sha256'],process=r['audited_process_sha256'],
        semantic=r['semantic_counts'],partial=r['incomplete_action_sets'],stats=f.state.vector[:5],final=observe(e,f),
        stop=r['stop'],exception=r.get('exception'))
    assert 110<=a[k]<130
    source.campaign.write(source.HERE/'NATURAL.json',result);print(ix,k,len(a),a[k:k+2],r['reason'],r['engine_floor'],r['cause'],flush=True)
if __name__=='__main__':run()
