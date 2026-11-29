from pathlib import Path
from ..augmenter import sample as route,candidate
from ...opening_edges.shrine.session import observer
from ...grids.verify import step
from experiments.sa_calibration_round6.reference import read,write
from experiments.common_relic193.pools import core_pools
from ...shop_range.audit import REL
HERE=Path(__file__).resolve().parent
SEED=7772465238672328358
def at(module=None,before_wheel=None):
    parent=candidate.wrap(route.timed_offers)
    row=next(v for v in read(route.HERE/'INPUTS.json') if v['seed']==SEED)
    e,s,_,f=route.at(row,module or parent);result=next(v for v in read(route.HERE/'RESULTS.json') if v['seed']==SEED)
    positions=e._augmenter.positions
    for aid in [*[110+positions.index(i) for i in result['first_two']],110]:
        f=step(s,f,aid)
    if before_wheel:before_wheel(e._source._env)
    f=step(s,f,result['after']['actions'][0])
    return e,s,f

def main():
    e,s,f=at();data=[];mapping,_=core_pools();mapping['RING_OF_THE_SNAKE']='Ring of the Snake'
    for i in range(3):
        v=f.state.vector;live=observer().audit(e._source._env);names=e._source._backend.CARD_IDS
        pot=lambda rng:[int(rng[1])%(1<<64),int(rng[2])%(1<<64),int(rng[0])]
        data.append(dict(step=i,floor=int(v[3]),event=int(v[9]),page=f.page,room=list(v[:32]),menu=[j for j,x in enumerate(f.supported_actions) if x],
           belt=list(v[17:22]),deck=[[names[c[0]-1],*c] for c in route.current_deck(e)],
           held=[(REL[int(v[32+2*j])],int(v[33+2*j])) for j in range(int(v[23]))],
           pools={n:[mapping[REL[c]] for c in live[n]] for n in ('common','uncommon','rare')},misc=pot(live['all_rng'][6]),relic=pot(live['all_rng'][11])))
        if i<2:f=step(s,f,110)
    write(HERE/'NATURAL.json',data)
if __name__=='__main__':main()
