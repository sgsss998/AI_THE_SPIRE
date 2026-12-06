from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from . import verify,nested,descendants
from ....deep_state.natural import run
from ....death_family.verify import to,step,deep
from ....oracles import physical

def playable(e,raw):
    compact=run.playable(e,raw)
    if getattr(e,"_r7_native_slimes",None):return [descendants.physical_action(i) for i in compact]
    return compact

def check():
    source=verify.HERE/'ROUTE-12--32-2.json'
    r=verify.read(source)['continued']
    e,s,f=to(nested,r['seed'],r['actions']);old=to(verify.candidate,r['seed'],r['actions'])[2]
    ids=deep.allowed(f)
    assert not deep.allowed(old) and ids
    assert f.state.vector[1770]==5 and all(f.state.vector[994+j*52]==0 for j in (2,3))
    assert not physical.audit_frame(f)
    branches=[]
    for j,a in enumerate(ids):
        if j:e,s,f=to(nested,r['seed'],r['actions'])
        g=step(s,f,a)
        assert not physical.audit_frame(g) and not physical.audit_transition(f,a,g)
        branches.append(dict(a=a,ids=deep.allowed(g),hp=[int(g.state.vector[994+j*52]) for j in range(5)]))
    prefix=verify.HERE/'FIVE-PREFIX.json';verify.write(prefix,dict(actions=r['actions']))
    follow=_local_dependencies(run.follow,playable=playable)
    after=follow(r['seed'],r['budget'],r['branch_from_floor'],flavor=r['variant'],edition=nested,from_record=prefix)
    assert run.replay(after)
    return dict(old_steps=len(r['actions']),recovered=ids,branches=branches,continued=after)
if __name__=='__main__':
    r=check();verify.write(verify.HERE/'NESTED.json',r);print(r['recovered'],r['continued']['reason'],r['continued']['end'])
