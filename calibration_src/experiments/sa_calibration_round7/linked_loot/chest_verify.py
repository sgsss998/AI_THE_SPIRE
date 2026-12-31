from concurrent.futures import ProcessPoolExecutor
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from ..special_loot import fixed,verify
from ..wall.verify import legal,step
from . import complete,survey

def branch(seed,choice,bottle_index=0):
    reach=_local_dependencies(verify.reach,candidate=complete,FIXED=fixed.V14)
    s,f=reach(seed);assert f.page=='COMBAT_REWARD',(seed,f.page)
    def take(a):
        nonlocal f
        v=f.state.vector;idx=322+6*(a-110);r=v[idx:idx+6] if 110<=a<170 else None
        old=f.page;f=step(s,f,a);w=f.state.vector
        log.append(dict(a=a,before=old,row=r,after=f.page,gold=[v[2],w[2]],keys=[v[14],w[14]],old_belt=v[16:22],new_belt=w[16:22],
                        old_relics=verify.events.relics(v),new_relics=verify.events.relics(w),bottled=w[3114:3118]))
    def find(k):return next((a for a in legal(f) if 110<=a<170 and f.state.vector[322+6*(a-110)]==k),None)
    log=[]
    if choice in ('key','relic'):
        g=find(4)
        if g and choice=='key':take(g)
        a=find(5 if choice=='key' else 2);take(a)
        if f.page=='CHEST_BOTTLE_ATTACK':
            opts=[a for a in legal(f) if 110<=a<170];refs=f.state.vector[2684:2684+len(opts)]
            pos=int(refs[bottle_index])-203
            take(opts[bottle_index])
            assert f.state.vector[3114:3118]==(2,pos+1,0,0)
        assert find(2) is None and find(5) is None
        if find(4):take(find(4))
    take(171);assert f.state.vector[6]==5
    return dict(seed=seed,choice=choice,bottle_index=bottle_index,log=log)

def job(seed):
    cases=[branch(seed,q) for q in ('relic','key','leave')]
    if seed==3000050:cases.extend(branch(seed,'relic',i) for i in range(1,9))
    return cases
if __name__=='__main__':
    with ProcessPoolExecutor(max_workers=2) as pool:out=sum(pool.map(job,survey.CHESTS),[])
    survey.write(survey.HERE/'CHEST_CLAIMS.json',dict(signature=complete.interface_signature().state_sha256,cases=out))
    print(len(out))
