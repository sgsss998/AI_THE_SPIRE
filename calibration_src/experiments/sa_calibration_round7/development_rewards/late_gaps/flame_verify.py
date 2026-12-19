from concurrent.futures import ProcessPoolExecutor
from experiments.sa_calibration_round6.reference import write,sha
from ...grids.verify import step
from ...wall.verify import legal
from ...death_family.verify import to
from ...event_results.session import deck
from ...bottled_treasure.session import observer,CARD_TYPES
from .. import survey
from . import bottle_build
from .survey import HERE
SEED=6538189552943042612
def run(j):
    r=next(r for _,r in survey.cases() if r['seed']==SEED)
    e,s,f=to(bottle_build,SEED,r['actions'])
    v=f.state.vector
    f=step(s,f,112)
    assert f.state.vector[17:22]==v[17:22] and legal(f)==[110,111,112,171]
    f=step(s,f,111);options=legal(f)
    assert f.page=='ELITE_BOTTLE_ATTACK' and options==list(range(110,120)) and f.policy_mask==f.supported_actions
    pic=f.state.vector;pos=int(pic[2684+j]-203);before=observer().deck(e._source._env)
    assert CARD_TYPES[str(before[pos][0]-1)]=='ATTACK' and not before[pos][3]
    f=step(s,f,110+j);w=f.state.vector;after=observer().deck(e._source._env)
    assert [i for i,(a,b) in enumerate(zip(before,after)) if a!=b]==[pos] and w[3115]==pos+1 and deck(w)==deck(v)
    f=step(s,f,171);assert f.state.vector[6]==5 and f.state.vector[3115]==pos+1
    return dict(seed=SEED,prefix=len(r['actions']),menu=options,action=110+j,physical=pos,card=before[pos],after=w[3114:3118])
if __name__=='__main__':
    with ProcessPoolExecutor(3) as p:data=list(p.map(run,range(10)))
    write(HERE/'FLAME.json',dict(code=sha(HERE/'elite_bottle.py'),cases=data))
    print(len(data),len({r['physical'] for r in data}))
