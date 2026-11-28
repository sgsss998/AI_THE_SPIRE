import gzip,json
from .. import grid_and_treasure as v26
from ..death_family.verify import to
from ..shop_range.audit import REL
from .survey import HERE
from ..event_results.session import relics
def records():
    path=HERE.parent/'regression/3753afe58d7817be200ebd8396c37e4bec2029be81c3c7ea438da5b9ab284641/games.jsonl.gz'
    return [(path.name,r) for r in map(json.loads,gzip.open(path,'rt')) if r['seed'] in (1000019,6000014)]
if __name__=='__main__':
    from importlib import import_module
    from pathlib import Path
    mod=next(p for p in HERE.parent.glob('*.py') if 'v27' in p.read_text())
    runtime=import_module('experiments.sa_calibration_round7.'+mod.stem)
    for p,r in records():
        e,s,f=to(runtime,r['seed'],r['actions']);v=f.state.vector;print(r['seed'],f.page,v[3:10],[(REL[i],n) for i,n in relics(v)],[(d['kind_name'],d['parameters'],REL.get(int(d['parameters'][0])) if d['kind']==2 else '') for d in e._source._current.choice_metadata['choices']],flush=True)
