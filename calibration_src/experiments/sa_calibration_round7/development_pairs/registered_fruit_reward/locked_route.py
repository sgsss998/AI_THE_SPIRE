"""Hold all old actions fixed to isolate a newly exposed input from the policy changing its choice."""
from . import source,edition
from ..following_combat.capture import replay,step,legal


def run():
    p=source.HERE;io=source.io;c=io.read(p/'CASE.json');actions=c['prefix']+c['old_continuation'];job=c['job']
    left,s0,a=replay(source.edition,job,[]);right,s1,b=replay(edition,job,[]);changed=[];visited=0
    for i in range(len(actions)+1):
        assert a.state.vector==b.state.vector and a.page==b.page and a.done==b.done and a.engine_steps==b.engine_steps,(i,a.page,b.page)
        if (legal(a),a.action_gaps)!=(legal(b),b.action_gaps):
            changed.append(dict(after=i,old=legal(a),new=legal(b),old_gap=a.action_gaps,new_gap=b.action_gaps))
        visited+=1
        if i<len(actions):
            assert actions[i] in legal(a) and actions[i] in legal(b)
            a=step(s0,a,actions[i]);b=step(s1,b,actions[i])
    assert a.done and b.state.vector[0]==0 and int(b.state.vector[3])==33 and visited==508
    assert changed==[dict(after=357,old=[105,171],new=[70,105,171],old_gap=('native_reward_legal_oracle_partial','inventory_or_claim_actions_unverified'),new_gap=())],changed
    io.write(p/'LOCKED.json',dict(signature=edition.interface_signature().state_sha256,parent=c['parent'],seed=job['seed'],state_comparisons=visited,
        old_inputs=len(actions),observation=len(b.state.vector),changes=changed,ending_floor=b.state.vector[3],ending_hp=b.state.vector[0]))

if __name__=='__main__':run()
