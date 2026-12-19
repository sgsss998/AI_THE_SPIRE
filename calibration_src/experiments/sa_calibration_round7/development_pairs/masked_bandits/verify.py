import json
from ...grids.verify import step
from ...wall.verify import legal
from ..following_combat.capture import replay
from ..combined_combat_belts import campaign as runner
from silent_env.runtime import UnverifiedSemanticsError
from . import baseline,edition,session
from .register import HERE

def view(f):
    actors=[]
    for k in (993,1045,1097):
        a=f.state.vector[k:k+52];actors.append(dict(wire=int(a[0]),hp=int(a[1]),max=int(a[2]),target=bool(a[6]),statuses=list(a[10:])))
    return dict(page=f.page,floor=int(f.state.vector[3]),hp=int(f.state.vector[0]),actors=actors,actions=legal(f),gaps=f.action_gaps)

def target(a):
    if 10<=a<60:return (a//10)-1
    if 75<=a<100:return (a-75)//5
    return None
def check(case):
    e,s,f=replay(edition,case['job'],case['prefix'])
    shown=view(f);alive={i for i,actor in enumerate(shown['actors']) if actor['target']}
    dead=set(range(3))-alive
    assert dead and alive
    assert all(not any(shown['actors'][slot]['statuses']) for slot in dead)
    offered=legal(f);assert offered and f.policy_mask==f.supported_actions and not f.action_gaps,(case['index'],shown,e._current.action_gaps,vars(e._raw).keys())
    r=e._raw;env=e._source._env
    assert {b.policy_id for b in r.bindings}==set(offered)
    assert all(target(a) not in dead for a in offered) and all(env.is_valid(b.simulator_id) for b in r.bindings)
    # A dead target must remain unreachable even when the corresponding same-card attack is available against its neighbor.
    denied={10+j*10+(a%10) for j in dead for a in offered if 10<=a<60}
    for a in denied:
        try:step(s,f,a)
        except (UnverifiedSemanticsError,ValueError):pass
        else:raise AssertionError(('offered corpse',case['seed'],a))
    branches=[]
    for i in sorted(alive):
        move=next((a for a in offered if target(a)==i),None)
        if move is None:continue
        # A clone of the exact input validates all physically bound actions without replaying or altering a published state.
        binding=next(b for b in r.bindings if b.policy_id==move);check=env.clone()
        assert check.step(binding.simulator_id)
        e2,s2,f2=replay(edition,case['job'],case['prefix']);post=step(s2,f2,move)
        assert tuple(check.observe())==e2._raw.raw_base
        branches.append(dict(target=i,action=move,wire=binding.simulator_id,after=view(post)))
    if not branches:
        a=170 if 170 in offered else offered[0];f=step(s,f,a);branches.append(dict(target=None,action=a,after=view(f)))
    return dict(seed=case['seed'],index=case['index'],start=shown,refused=sorted(denied),branches=branches)
def run():
    cases=baseline.cases();results=[]
    for case in cases:
        results.append(check(case));print('case',case['index'],len(results[-1]['branches']),results[-1]['start']['actions'],flush=True)
    (HERE/'RESULT.json').write_text(json.dumps(dict(signature=edition.interface_signature().state_sha256,items=results),indent=2)+'\n')
if __name__=='__main__':run()
