from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from experiments.sa_calibration_round6.reference import read,write,sha
from experiments.sa_calibration_round7.death_family.verify import to,step
from experiments.sa_calibration_round7.wall.verify import legal
from silent_env.runtime import StaleFrameError
from . import candidate,survey,session

HERE=survey.HERE
def jobs():
    old=read(HERE/'BASELINE.json')['games'];docs={r['seed']:r for r in survey.inputs()}
    for r in old:
        for p in r['points']:
            yield r['seed'],docs[r['seed']]['actions'][:p['index']],p

def execute(job):
    seed,prefix,was=job;e,s,f=to(candidate,seed,prefix);v=f.state.vector
    assert f.page=='EVENT_RESULT' and len(was['legal'])==1 and was['legal']==[110]
    expected={110}
    for j,p in enumerate(v[17:17+int(v[16])]):
        if p:
            expected.add(105+j)
            if p in session.pot.OUTSIDE:expected.add(70+j)
    offered=legal(f);proof=set(offered)==expected and f.policy_mask==f.supported_actions and not f.action_gaps
    branches=[]
    for j,a in enumerate(offered):
        if j:e,s,f=to(candidate,seed,prefix)
        old=f.state.vector;new=step(s,f,a)
        if a==110:
            assert new.state.vector[6]==5 and new.state.vector[:3]==old[:3] and new.state.vector[17:22]==old[17:22]
        else:
            assert new.page=='EVENT_RESULT' and new.engine_steps==f.engine_steps+1
            if 105<=a<110:
                k=a-105;belt=list(old[17:22]);belt[k]=0
                assert new.state.vector[:3]==old[:3] and list(new.state.vector[17:22])==belt
            else: k=a-70
            carry=new.state.vector;after=step(s,new,110)
            assert after.state.vector[6]==5 and after.state.vector[:3]==carry[:3] and after.state.vector[17:22]==carry[17:22]
            branches.append(dict(action=a,slot=k,previous_belt=old[17:22],belt_after=carry[17:22],hp_before=old[:2],hp_after=carry[:2]))
        try:s.step(a,frame_id=f.frame_id,action_version=f.action_version)
        except StaleFrameError:pass
        else:raise AssertionError('Expired event input repeated')
    return dict(seed=seed,prefix_steps=len(prefix),event=was['name'],expected=sorted(expected),offered=offered,complete=proof,extra=branches)
if __name__=='__main__':
    with ProcessPoolExecutor(max_workers=3) as workers:rows=list(workers.map(execute,jobs()))
    print(len(rows),sum(x['complete'] for x in rows),Counter(a['action'] for x in rows for a in x['extra']))
    write(HERE/'RESULT.json',dict(rows=rows,real=sha(HERE/'ORIGINAL.json'),runtime=sha(HERE/'session.py')))
