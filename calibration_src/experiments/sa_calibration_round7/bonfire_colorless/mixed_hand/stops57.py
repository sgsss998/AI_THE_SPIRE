from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import gzip,json
from ... import timed_library as legacy
from ...grids.verify import step
from ...combat_edges.last_stops.choices.session import cards
from ...death_family import session as death
from ...shop_range.audit import REL,POT
from . import examples
from ..verify import keys
from experiments.sa_calibration_round6.reference import write
WANTED={6865764266203531324,5702769676937339510,7772465238672328358}
def trial(r):
    e=legacy.make_engine();s=legacy.make_session(e);f=s.reset(r['seed']);before=None
    for a in r['actions']:
        before=f;f=step(s,f,a)
    raw=e._raw
    menus=[]
    for x in (before,f,e._current):
        v=x.state.vector
        menus.append(dict(page=x.page,gaps=x.action_gaps,legal=keys(x),state=v[:32],relics=[REL.get(n) for n in v[32:112:2] if n],belt=[POT.get(n) for n in v[17:22] if n],
            hand=[e._source._backend.CARD_IDS[int(v[1253+6*i])-1] for i in range(10) if v[1253+6*i]],enemies=[v[993+i*52:1006+i*52] for i in range(5)]))
    sel=dict(raw.choice_metadata['selection']);m=getattr(e,'_remaining_menu',None)
    return dict(seed=r['seed'],actions=r['actions'],menus=menus,raw=[(d.policy_id,d.simulator_id,d.operation) for d in raw.bindings],source=[i for i,x in enumerate(raw.backend_mask) if x],selection=sel,picker=None if not m else dict(task=m.task,layout=vars(m.layout) if m.layout else None),
        physical=cards(e) if f.state.vector[7] else None,witness=death.r3.ordinary.observer().inspect(e._source._env) if f.state.vector[7] else None)
def main():
    batch=examples.HERE.parents[1]/'runs/discovery-mix-10000-v57';rows=[]
    for p in batch.glob('shard-*.gz'):
        with gzip.open(p,'rt') as stream:rows.extend(r for r in map(json.loads,stream) if r['seed'] in WANTED)
    with ProcessPoolExecutor(2) as pool:results=list(pool.map(trial,rows))
    write(examples.HERE/'STOPS57.json',results)
if __name__=='__main__':main()
