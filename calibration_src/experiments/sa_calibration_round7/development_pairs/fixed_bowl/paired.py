"""Replay the entire registered game in its old and new editions, including the initial process words."""
from hashlib import sha256
from ... import campfire_event_and_nightmare as old
from ...episode import state_bytes
from .import edition
from .source import HERE,campaign,at,source,step

def run():
    case,game,job=source()
    source_e,source_s,before=at(old,0)
    candidate_e,candidate_s,current=at(edition,0)
    updates=[];digest=sha256();frames=0
    for i in range(len(game['actions'])+1):
        assert before.state.vector==current.state.vector and before.engine_steps==current.engine_steps and before.done==current.done
        assert before.supported_actions==current.supported_actions and before.page==current.page
        assert before.action_version==current.action_version and source_e._raw.packet_sha256==candidate_e._raw.packet_sha256
        if (before.action_gaps,before.policy_mask)!=(current.action_gaps,current.policy_mask):
            assert before.action_gaps==('native_reward_legal_oracle_partial',) and before.policy_mask is None
            assert not current.action_gaps and current.policy_mask==current.supported_actions
            updates.append(i)
        digest.update(state_bytes(current.state.vector));digest.update(bytes(current.supported_actions));frames+=1
        if i<len(game['actions']):
            a=game['actions'][i];before=step(source_s,before,a);current=step(candidate_s,current,a)
    assert current.done and current.state.vector[0]==0 and updates==[r['index'] for r in case['partial_menus']]
    out=dict(actions=len(game['actions']),equal_physical_and_public_states=frames,old=old.interface_signature().state_sha256,
             candidate=edition.interface_signature().state_sha256,policy_certification_changes=updates,trajectory=digest.hexdigest(),
             state_width=len(current.state.vector),action_width=len(current.supported_actions),seed=job['seed'],process=job['process_rng'],
             end='loss',end_floor=current.state.vector[3])
    campaign.write(HERE/'PAIRED.json',out)
    print(frames,updates,out['candidate'],flush=True)
if __name__=='__main__':run()
