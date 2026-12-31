from concurrent.futures import ProcessPoolExecutor
from . import candidate,sample
from ..grids.verify import step
from ..bonfire_colorless.verify import keys
from ..selection_inventory.card_potions import session as effects
from experiments.sa_calibration_round6.reference import write
def branch(case):
    operation,first,second=case;e,s,b,f=sample.at(candidate)
    base=f;actions=keys(f);assert actions==[70,105,110,111,112],(f.page,f.action_gaps,actions,e._current.action_gaps)
    def snap(g):
        v=g.state.vector;env=e._source._env
        return dict(page=g.page,gaps=g.action_gaps,actions=keys(g),hp=v[0],faces=[e._source._backend.CARD_IDS[int(v[323+6*j])-1] for j in range(3) if v[322+6*j]==1],
            resources=[int(v[i]) for i in (0,1,2,900,901)],enemies=[(int(v[i]),int(v[i+1]),int(v[i+3])) for i in range(993,1253,52) if v[i]],belt=v[17:22],rng=effects.extension().rng(env),hand=effects.extension().cards(env)[0],queue=v[3173:3223])
    history=[snap(base)]
    if operation:
        f=step(s,f,operation);history.append(snap(f));assert keys(f)==[110,111,112]
    f=step(s,f,110+first);history.append(snap(f))
    if second is not None:
        assert keys(f)==[110,111,112,177],(operation,first,second,keys(f),f.action_gaps)
        f=step(s,f,second);history.append(snap(f))
    assert keys(f) and f.page=='DELEGATED' and 170 in keys(f),(operation,first,second,keys(f),f.action_gaps)
    return dict(case=case,history=history)
def main():
    jobs=[(70,0,111),(105,0,None),(None,0,None)]+[(70,j,k) for j in range(3) for k in (110,111,112,177) if (j,k)!=(0,111)]+[(105,j,None) for j in (1,2)]
    rows=[]
    with ProcessPoolExecutor(3) as pool:
        for r in pool.map(branch,jobs):
            rows.append(r)
            if len(rows)==3:write(sample.HERE/'FIRST_BRANCHES.json',rows)
    write(sample.HERE/'SIMULATOR.json',rows)
if __name__=='__main__':main()
