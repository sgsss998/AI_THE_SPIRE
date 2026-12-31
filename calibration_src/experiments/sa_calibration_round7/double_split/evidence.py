from pathlib import Path
import sqlite3,json
from experiments.sa_calibration_round6.reference import sha,write
from ..campaign import RUNS
from ..death_family.verify import to
from ..grids.verify import step
from .. import city_inventory as v39
from ..death_family import session as family
HERE=Path(__file__).resolve().parent
SEEDS=(1779947905639916263,2710528183698877394)
def originals():
    path=RUNS/'discovery-late-10000-v39'/'progress.sqlite3'
    with sqlite3.connect(f'file:{path}?mode=ro',uri=True) as con:
        return [r for (data,) in con.execute('select data from episodes') if (r:=json.loads(data))['seed'] in SEEDS]
def source():
    paths=[dict(seed=r['seed'],actions=r['actions'],cause=r['cause']) for r in originals()]
    write(HERE/'PREFIXES.json',paths)
def read():
    return json.loads((HERE/'PREFIXES.json').read_text())
def debug():
    for r in read():
        e,s,b=to(v39,r['seed'],r['actions'][:-1])
        f=step(s,b,r['actions'][-1]);print(r['seed'],[b.engine_steps,f.engine_steps])
        for p in (b,f):
            print(p.page,p.action_gaps,[(z[:10],[(k,x) for k,x in family.STATUS.items() if z[x]]) for z in family.r3.ordinary.rows(p.state.vector) if z[0]],flush=True)
        node=s
        while not isinstance(node,family.r3.TransitionSession):
            node=next(vars(node)[k] for k in ('base','delegate','owner') if k in vars(node))
        src=node.pages._source
        print('frame',list(vars(f)),'state',list(vars(f.state)), 'actions', [i for i,z in enumerate(src.supported_actions) if z], 'raw',e._raw.page if hasattr(e._raw,'page') else '', flush=True)
if __name__=='__main__':source();debug()
