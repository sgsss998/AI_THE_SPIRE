"""Reject false target rosters, forged purse/objects and already consumed reward tokens."""
from unittest.mock import patch
from experiments.reward_ui_adapter.adapter import Unsupported
from . import source,edition,session

def run():
    job,route=source.read();prefix=route['actions'];e,s,f=source.replay(edition,job,prefix[:-1])
    raw=session.existing.rewards.enemy_receipt
    def wrong(*args):return [dict(m,id='TASKMASTER') if m['id']=='BEAR' else m for m in raw(*args)]
    with patch.object(session.existing.rewards,'enemy_receipt',wrong):stop=source.step(s,f,prefix[-1])
    assert stop.page=='REWARD_UNVERIFIED' and not any(stop.supported_actions)
    e,s,f=source.replay(edition,job,prefix);owner=e._inner.delegate._reward;assert isinstance(owner,session.Reward)
    failed=[]
    for label,kind in (('gold',4),('mask',2),('potion',3),('shown card',1)):
        clone=object.__new__(session.Reward);clone.provider=owner.provider;clone.p=owner.p
        slot=next(i for i,r in enumerate(owner.rows) if r[0]==kind)
        rows=list(owner.rows);r=list(rows[slot]);r[1]+=1;rows[slot]=tuple(r);clone.rows=rows
        try:clone.preflight()
        except Unsupported:failed.append(label)
        else:raise AssertionError(label)
    token=owner.token;clone_state=owner.provider.backend._env.clone();raw_before=tuple(clone_state.observe())
    assert not any(f.action_gaps) and clone_state.steps==owner.p.step_count
    old=f;f=source.step(s,f,110)
    assert f.state.vector[2]==old.state.vector[2]+26
    try:owner.step(110,token=token)
    except Unsupported:failed.append('expired purchase token')
    else:raise AssertionError('Expired reward menu accepted a second purchase')
    assert tuple(clone_state.observe())==raw_before
    source.campaign.write(source.HERE/'NEGATIVE.json',dict(signature=edition.interface_signature().state_sha256,rejected=['other enemy encounter',*failed]))
if __name__=='__main__':run()
