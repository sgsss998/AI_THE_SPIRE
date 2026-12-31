from dataclasses import replace
from experiments.reward_ui_adapter.adapter import Unsupported
from ..following_combat.capture import replay,step
from . import capture,edition,session


def run():
    c=capture.io.read(capture.HERE/'CASE.json');e,s,b=replay(edition,c['job'],c['prefix'][:-1]);f=step(s,b,c['prefix'][-1])
    owner=e._inner.delegate._reward;assert type(owner) is session.EnergyBowl
    v=owner.p.base;assert session.inventory(v);rejected=[]
    for name,addr,code in [('wrong act',4,1),('wrong ascension',5,19),('bad number of relics',23,5),
                           ('unrelated waist potion',17,4),('unexpected belt size',16,3)]:
        z=list(v);z[addr]=code;assert not session.inventory(tuple(z));rejected.append(name)
    z=list(v);z[17:19]=[session.ENERGY,session.ENERGY];assert not session.inventory(tuple(z));rejected.append('two unverified bottles')
    z=list(v);z[32]=session.prior.relic_id('BUSTED_CROWN');assert not session.inventory(tuple(z));rejected.append('missing Ectoplasm')
    assert not session.cleared(replace(b,engine_steps=b.engine_steps-1),f);rejected.append('stale victory')
    original=f
    partial=replace(f,policy_mask=None,action_gaps=('unverified_new_control',))
    assert session.project(partial,e) is partial;rejected.append('unrelated action gap')
    stale=replace(f,engine_steps=f.engine_steps+1,policy_mask=None,action_gaps=('native_reward_legal_oracle_partial',))
    assert session.project(stale,e) is stale;rejected.append('stale menu binding')
    bad=replace(f,supported_actions=tuple(a or i==70 for i,a in enumerate(f.supported_actions)),policy_mask=None,
        action_gaps=('native_reward_legal_oracle_partial',));assert session.project(bad,e) is bad;rejected.append('invented out-of-combat drink')
    gold=next(a for a,(op,_) in owner.choices.items() if op=='gold')
    p=owner.p
    try:owner.step(gold,token='not the current menu')
    except Unsupported:rejected.append('replayed wallet token')
    else:raise AssertionError('stale token credited')
    assert owner.p==p and original is f
    f=step(s,f,gold);assert f.state.vector[2]==v[2]==8 and not any(r[0]==4 for r in owner.rows)
    capture.io.write(capture.HERE/'NEGATIVE.json',dict(signature=edition.interface_signature().state_sha256,rejected=rejected))


if __name__=='__main__':run()
