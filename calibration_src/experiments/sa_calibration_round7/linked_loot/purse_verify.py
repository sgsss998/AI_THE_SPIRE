from concurrent.futures import ProcessPoolExecutor
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from ..special_loot import fixed,verify
from ..wall.verify import legal,step
from . import candidate,survey
def branch(seed,regular_first):
    reach=_local_dependencies(verify.reach,candidate=candidate,FIXED=fixed.V14)
    s,f=reach(seed);assert f.page=='COMBAT_REWARD',(seed,f.page)
    def pick(kind):return next((a for a in legal(f) if 110<=a<170 and f.state.vector[322+6*(a-110)]==kind),None)
    log=[]
    def press(a):
        nonlocal f
        v=f.state.vector;idx=322+6*(a-110);r=v[idx:idx+6] if 110<=a<170 else None
        f=step(s,f,a);w=f.state.vector
        log.append(dict(public_action=a,row=r,old_gold=v[2],new_gold=w[2],old_count=v[22],new_count=w[22],old_belt=v[17:19],new_belt=w[17:19]))
    v=f.state.vector
    assert v[322]==v[328]==4 and (v[324],v[330])==(1,0)
    expected=v[2]+v[323]+v[329]
    press(111 if regular_first else 110);press(110)
    assert f.state.vector[2]==expected
    if pick(3) is not None:
        if all(f.state.vector[17:19]):
            press(pick(3));press(105)
        press(pick(3))
    press(pick(15));press(177);press(pick(15));press(pick(1))
    assert not [a for a in legal(f) if 110<=a<170]
    press(171);assert f.state.vector[6]==5
    return dict(seed=seed,regular_first=regular_first,history=log)

def job(seed):return [branch(seed,order) for order in (True,False)]
if __name__=='__main__':
    with ProcessPoolExecutor(max_workers=2) as pool:cases=sum(pool.map(job,survey.THIEVES),[])
    survey.write(survey.HERE/'PURSE_CLAIMS.json',dict(signature=candidate.interface_signature().state_sha256,cases=cases))
    print(len(cases))
