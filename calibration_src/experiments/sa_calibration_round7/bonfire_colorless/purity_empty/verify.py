import gzip,json
from collections import Counter
import random
from pathlib import Path
from ... import timed_inventory as parent
from ...episode import select,fingerprint
from ...grids.verify import step
from ..verify import keys
from experiments.sa_calibration_round6.reference import write
from .session import install
HERE=Path(__file__).resolve().parent

def checked():
    p=next((HERE.parents[1]/'regression').glob('372085*/games.jsonl.gz'))
    with gzip.open(p,'rt') as z:row=next(v for v in map(json.loads,z) if v['seed']==1000062)
    e=install(parent.make_engine());s=parent.make_session(e);f=s.reset(row['seed'])
    before=None
    for i,a in enumerate(row['actions']):
        if i==len(row['actions'])-1:before=f
        f=step(s,f,a)
    receipt=e._purity_empty_receipt
    assert f.page=='DELEGATED' and 170 in keys(f) and f.state.vector[0]==before.state.vector[0]
    assert receipt['additional_user_inputs']==0 and f.state.vector[1253]==0
    recovered=dict(page=f.page,actions=keys(f),hp=f.state.vector[0],floor=f.state.vector[3])
    roll=random.Random(row['seed']);visits=Counter();actions=[]
    while f.state.vector[0]>0 and not f.done and keys(f) and len(actions)<1000:
        stamp=fingerprint(f);visits[stamp]+=1;a=select(f,keys(f),roll,'survival',visits);f=step(s,f,a);actions.append(a)
    return dict(seed=row['seed'],prefix=row['actions'],first=259,old_actions=[],source_receipt=receipt,recovered=recovered,continuation=actions,end=dict(page=f.page,hp=f.state.vector[0],floor=f.state.vector[3],actions=keys(f),gaps=list(f.action_gaps)))
if __name__=='__main__':write(HERE/'RESULT.json',checked())
