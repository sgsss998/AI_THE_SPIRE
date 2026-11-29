from dataclasses import replace
from experiments.reward_ui_adapter.adapter import Unsupported
from . import source,edition,session
from ..following_combat.capture import replay,step,legal


def run():
    p=source.HERE;io=source.io;c=io.read(p/'CASE.json')
    e,s,f=replay(edition,c['job'],c['prefix']);h=e._inner.delegate._reward
    assert type(h) is session.StandaloneFruit and legal(f)==[70,105,171]
    v=h.p.base;token=h.token;changed=[];idx=session.slot(v);assert idx==0
    for name,offset,n in [('wrong ascension',5,19),('wrong room',8,4),('wrong act',4,1),('unrelated bottle',17,4),
                          ('additional potion',18,4),('wrong belt width',16,3),('unexpected relic',32,session.relic_id('SACRED_BARK'))]:
        z=list(v);z[offset]=n;assert session.slot(tuple(z)) is None;changed.append(name)
    correct=list(v);correct[17]=0;correct[0]+=5;correct[1]+=5
    for name,k in [('missing current HP',0),('incorrect maximum HP',1),('gold changed',2),('spurious card',22),('new reward row',322),('wrong belt slot',18)]:
        w=correct[:];w[k]+=1;assert not session.settled(v,w,0);changed.append(name)
    assert not session.settled(v,correct,1);changed.append('wrong target slot')
    stale=replace(f,engine_steps=f.engine_steps-1,policy_mask=None,action_gaps=('native_reward_legal_oracle_partial',));assert session.project(stale,e) is stale
    changed.append('stale frame')
    w=replace(f,action_gaps=('other_unresolved_action',),policy_mask=None);assert session.project(w,e) is w;changed.append('unrelated warning')
    f=step(s,f,70);assert e._raw.raw_base==tuple(correct)
    try:h.step(70,token=token)
    except Unsupported:changed.append('same bottle used twice')
    else:raise AssertionError('Reused fruit')
    assert legal(f)==[171] and e._raw.raw_base==tuple(correct)
    io.write(p/'NEGATIVE.json',dict(signature=edition.interface_signature().state_sha256,cases=changed))


if __name__=='__main__':run()
