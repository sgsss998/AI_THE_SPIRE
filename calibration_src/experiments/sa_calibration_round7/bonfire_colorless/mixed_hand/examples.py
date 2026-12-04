from concurrent.futures import ProcessPoolExecutor
import json,gzip
from ... import timed_inventory as old
from ...grids.verify import step
from ...combat_edges.last_stops.choices.session import cards
from .survey import BATCH,HERE
from experiments.sa_calibration_round6.reference import write
from ..verify import keys
JOBS={'attack':(4803115612943998049,37),'skill':(4229968304288526184,13),'purity':(8965945927545812005,95),
      'discard':(7773363850536693537,69),'gamble':(3216868323737746638,46)}
def source(seed):
    for p in sorted(BATCH.glob('shard-*.gz')):
        with gzip.open(p,'rt') as f:
            for r in map(json.loads,f):
                if r['seed']==seed:return r
    raise KeyError(seed)
def at(seed,offset,edition=old):
    row=source(seed);e=edition.make_engine();s=edition.make_session(e);f=s.reset(seed)
    for aid in row['actions'][:offset]:f=step(s,f,aid)
    return e,s,f
def review(item):
    name,(seed,n)=item;e,s,f=at(seed,n);r=e._raw
    return dict(name=name,seed=seed,index=n,card_inputs=source(seed)['actions'][:n],frames=[dict(page=x.page,gaps=x.action_gaps,actions=keys(x),engine_steps=x.engine_steps) for x in (f,e._current)],
        description=dict(r.choice_metadata['selection']),metadata=[(b.policy_id,b.simulator_id,b.operation) for b in r.bindings],
        backend=[i for i,x in enumerate(r.backend_mask) if x],layout=dict(remaining=r.hand_order.remaining,selected=r.hand_order.selected),cards=cards(e))
if __name__=='__main__':
    with ProcessPoolExecutor(2) as pool:rows=list(pool.map(review,JOBS.items()))
    write(HERE/'EXAMPLES.json',rows)
