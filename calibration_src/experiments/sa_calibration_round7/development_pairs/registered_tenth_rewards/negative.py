from copy import deepcopy
from dataclasses import replace
from experiments.reward_ui_adapter.adapter import Unsupported
from . import capture,edition,session
from ..following_combat.capture import replay,step
from ...death_family import session as combat


def verify():
    p=capture.HERE;c=capture.io.read(p/'CASE.json');e,s,b=replay(edition,c['job'],c['prefix'][:-1])
    proof=e._inner.delegate._pickup_purses
    f=step(s,b,c['prefix'][-1]);owner=e._inner.delegate._reward
    assert type(owner) is session.TwoPurses and tuple(proof[3])==(40,40)
    env=e._source._env;amount=session.owed(b,f,proof,env)
    assert amount==40 and amount!=sum(proof[3])
    diag=combat.r3.ordinary.observer().inspect(env);assert session.one_escaped(diag,f.engine_steps)
    missed=[]
    for label in ('both escaped','escaped monster also dead','revivable target','queue pending','actor order flipped','stale end'):
        wrong=deepcopy(diag)
        if label=='both escaped':wrong['rows'][1].update(hp=1,escaping=True)
        if label=='escaped monster also dead':wrong['rows'][0]['hp']=0
        if label=='revivable target':wrong['rows'][1]['half_dead']=True
        if label=='queue pending':wrong['queue']=1
        if label=='actor order flipped':wrong['rows'].reverse()
        if label=='stale end':wrong['steps']+=1
        assert not session.one_escaped(wrong,f.engine_steps),label
        missed.append(label)
    assert session.owed(b,f,(proof[0]-1,*proof[1:]),env) is None;missed.append('stale balance snapshot')
    assert session.owed(b,f,(*proof[:3],(60,20)),env)==20;missed.append('escaping 60 excluded')
    for label,value in [('sum of both purses',80),('wrong victim amount',20),('ordinary purse used as stolen',19)]:
        try:session.TwoPurses(owner.provider,owner.core,value)
        except Unsupported:missed.append(label)
        else:raise AssertionError(label)
    for label,position,change in [('wrong act',4,1),('non A20',5,10),('other drink',17,4),('extra relic',23,4)]:
        v=list(e._raw.raw_base);v[position]=change;assert not session.inventory(tuple(v));missed.append(label)
    unrelated=replace(f,action_gaps=('different_unknown_action',),policy_mask=None)
    assert session.project(unrelated,e) is unrelated;missed.append('unrelated incomplete menu')
    capture.io.write(p/'NEGATIVE.json',dict(signature=edition.interface_signature().state_sha256,rejected=missed,purse=amount))


if __name__=='__main__':verify()
