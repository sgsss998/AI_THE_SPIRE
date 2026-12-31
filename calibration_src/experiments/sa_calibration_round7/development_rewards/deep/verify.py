from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import json
from ...grids.verify import step
from ...deep_state.gremlin_leader.verify import at
from ...wall.verify import legal
from ...event_results.session import deck,relics
from experiments.sa_calibration_round6.reference import write,sha
from . import build

HERE=Path(__file__).resolve().parent
R7=HERE.parent.parent
STONE=R7/'deep_state/regrow/poison-90.json'
CHEST=R7/'deep_state/endgame_search/KEYS_PORTFOLIO.json'
def branch(spec):
    event,path=spec
    record=json.loads((STONE if event is not None else CHEST).read_text())
    e,s,f=at(build,record['seed'],record['actions'][:-1])
    before=f.state.vector
    start=110+event if event is not None else record['actions'][-1]
    f=step(s,f,start)
    got=f.state.vector
    raw=e._source._current
    physical=[list(d['parameters']) for d in raw.choice_metadata['choices']]
    assert f.page=='COMBAT_REWARD',(f.page,f.action_gaps)
    if event is not None:assert got[0]==before[0]-5*event and len(physical)==2+event
    else:assert len(deck(got))==len(deck(before))+1
    out=[]
    for a in path:
        v=f.state.vector;menu=legal(f)
        assert a in menu and not f.action_gaps,(f.page,f.action_gaps,menu,a)
        f=step(s,f,a);w=f.state.vector
        if event is not None and v[6]==10 and a!=177:
            ix=322+6*(a-110)
            assert deck(w)==deck(v)+((v[ix+1],v[ix+2]),)
        if event is None and a==111:assert w[14]==1 and relics(w)==relics(v)
        if event is None and a==110:assert relics(w)==relics(v)+((32,1),) and w[14]==0
        out.append(dict(menu=menu,action=a,page=f.page,hp=w[0],key=w[14],deck_size=w[22],relics=w[23]))
    assert f.state.vector[6]==5
    return dict(seed=record['seed'],prefix=len(record['actions'])-1,event_choice=event,start=start,hp=got[0],physical=physical,actions=out)

SPECS=[(0,[110,110,171]),(1,[111,110,110,110,171]),(2,[112,177,111,110,111,110,110,110,171]),
       (2,[171]),(None,[111,171]),(None,[110,171]),(None,[171])]
def main():
    with ProcessPoolExecutor(3) as pool:
        data=[]
        for r in pool.map(branch,SPECS):
            data.append(r);print(r['event_choice'],r['actions'][-1],flush=True)
    write(HERE/'ROUTES.json',dict(source=sha(HERE/'session.py'),stone=sha(STONE),chest=sha(CHEST),branches=data))
if __name__=='__main__':main()
