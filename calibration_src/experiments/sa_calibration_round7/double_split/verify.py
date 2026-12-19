from concurrent.futures import ProcessPoolExecutor
from experiments.sa_calibration_round6.reference import write,sha
from silent_env.runtime import StaleFrameError,UnverifiedSemanticsError
from . import candidate,session,evidence
from ..death_family.verify import to
from ..grids.verify import step
from ..wall.verify import legal

def rows(f):
    v=f.state.vector
    return list(session.first.HOUSE.ROWS(v))+[v[-106:-54],v[-54:-2]]

def details(f):
    return [dict(id=z[0],hp=z[1],maximum=z[2],block=z[3],live=z[6],intent=z[7],
                 powers={n:z[k] for n,k in session.family.STATUS.items() if z[k]}) for z in rows(f)]

def position(a):
    if 10<=a<60:return (a-10)//10
    if 75<=a<100:return (a-75)//5
    if 193<=a<213:return 5+(a-193)//10
    if 213<=a<223:return 5+(a-213)//5
    return None

def trial(task):
    r,a=task;e,s,f=to(candidate,r['seed'],r['actions']);env=e._source._env
    assert legal(f) and f.policy_mask==f.supported_actions and not f.action_gaps
    assert f.state.vector[1770]==7 and all(rows(f)[i][6]==0 for i in (1,4,5))
    chosen=s.reverse[a];binding=next(b for b in e._raw.bindings if b.policy_id==chosen)
    clone=env.clone()
    assert clone.is_valid(binding.simulator_id) and clone.step(binding.simulator_id)
    before=details(f);g=step(s,f,a);after=details(g) if g.state.vector[1770]==7 else None
    assert list(clone.observe())==list(env.observe()),(r['seed'],a)
    j=position(a)
    if j is not None:
        assert j in (0,2,3,6) and before[j]['live']
        assert session.coordinate(binding.policy_id)==a and session.ORDER[j]==(chosen-10)//10
    try:step(s,f,a)
    except StaleFrameError:pass
    else:raise AssertionError('Accepted a stale target')
    if after:assert all(after[i]['live']==0 for i in (1,4,5))
    return dict(seed=r['seed'],step=f.engine_steps,public_action=a,actual_action=binding.simulator_id,physical_position=j,
                original_kernel_coordinate=chosen,before=before,after=after,next_page=g.page,next_hp=g.state.vector[0],next_actions=legal(g))

def cases():
    for r in evidence.read():
        e,s,f=to(candidate,r['seed'],r['actions'])
        assert not f.action_gaps and legal(f)
        for a in legal(f):yield r,a

def check_never_target_ghosts():
    for r in evidence.read():
        e,s,f=to(candidate,r['seed'],r['actions'])
        forbidden={a for a in range(session.WIDTH) if position(a) is not None and not rows(f)[position(a)][6]}
        for a in forbidden:
            assert not f.supported_actions[a]
            try:step(s,f,a)
            except UnverifiedSemanticsError:pass
            else:raise AssertionError('Targeted a dead or vanished actor')

def main():
    check_never_target_ghosts()
    with ProcessPoolExecutor(3) as p:out=list(p.map(trial,cases()))
    write(evidence.HERE/'BRANCHES.json',dict(sources={k:sha(evidence.HERE/k) for k in ('session.py','PREFIXES.json','RETAIL.json')},branches=out))
    print(len(out),[(r['seed'],r['public_action'],r['physical_position']) for r in out if r['physical_position'] is not None])
if __name__=='__main__':main()
