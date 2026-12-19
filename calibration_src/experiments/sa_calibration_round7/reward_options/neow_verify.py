from concurrent.futures import ProcessPoolExecutor
from itertools import permutations
from experiments.sa_calibration_round6.reference import write,read
from ..wall.verify import legal
from ..death_family.verify import to,step
from silent_env.runtime import StaleFrameError
from ..shop_range.session import OUTSIDE
from . import open_candidate as candidate,survey

def games():
    input={r['seed']:r for r in survey.runs()}
    for g in read(survey.HERE/'V29.json'):
        points=[p for p in g['rows'] if p['page']=='NEOW_POTION_REWARD']
        if points:yield g['seed'],input[g['seed']]['actions'][:points[0]['i']],points,input[g['seed']]['actions']

def job(arg):
    seed,prefix,old,all_actions=arg
    def fresh():return to(candidate,seed,prefix)
    def checked(s,f,a):
        available=legal(f);v=f.state.vector
        offers=[int(v[k+1]) for k in range(322,706,6) if v[k]==3];rights={*range(110,110+len(offers)),171}
        for j,p in enumerate(v[17:19]):
            if p:rights.add(105+j)
            if p in OUTSIDE:rights.add(70+j)
        assert set(available)==rights and f.policy_mask==f.supported_actions and not f.action_gaps
        n=step(s,f,a)
        try:s.step(a,frame_id=f.frame_id,action_version=f.action_version)
        except StaleFrameError:pass
        else:raise AssertionError('Reused Neow input')
        return n
    archived=[]
    for p in old:
        e,s,f=to(candidate,seed,all_actions[:p['i']]);assert f.page==p['page']
        branches=legal(f);delta=sorted(set(branches)-set(p['legal']))
        for a in branches:
            e,s,f=to(candidate,seed,all_actions[:p['i']]);n=checked(s,f,a)
        archived.append(dict(i=p['i'],before=p['legal'],after=branches,restored=delta))
    e,s,f=fresh();v=f.state.vector;offers=[int(v[i+1]) for i in range(322,706,6) if v[i]==3];routes=[]
    for order in permutations(range(3)):
        for discard in (0,1):
            e,s,f=fresh();left=list(range(3));path=[]
            def go(a):
                nonlocal f
                bef=f;f=checked(s,f,a);path.append(dict(a=a,belt_before=bef.state.vector[17:19],belt_after=f.state.vector[17:19],
                                                      hp=f.state.vector[:2],steps=f.engine_steps))
            for i,idx in enumerate(order):
                sel=110+left.index(idx)
                if i==2:
                    oldf=f;go(sel);assert f.engine_steps==oldf.engine_steps and f.state.vector==oldf.state.vector
                    go(105+discard)
                go(sel);left.remove(idx)
            if 70 in legal(f):go(70)
            elif 71 in legal(f):go(71)
            go(171);assert f.state.vector[6]==5
            routes.append(path)
    return dict(seed=seed,prefix=prefix,archived=archived,offers=offers,branch_routes=routes)
if __name__=='__main__':
    with ProcessPoolExecutor(2) as pool:out=list(pool.map(job,games()))
    write(survey.HERE/'NEOW.json',out);print(len(out),sum(len(r['archived']) for r in out),sum(len(r['branch_routes']) for r in out))
