import gzip,json
from .. import boxes_and_discovery as v27
from ..death_family.verify import to
from ..shop_range.audit import REL
from .survey import HERE
from ..event_results.session import relics
def records():
    path=HERE.parent/'regression/3753afe58d7817be200ebd8396c37e4bec2029be81c3c7ea438da5b9ab284641/games.jsonl.gz'
    return [(path.name,r) for r in map(json.loads,gzip.open(path,'rt')) if r['seed'] in (1000019,6000014)]
if __name__=='__main__':
    for p,r in records():
        e,s,f=to(v27,r['seed'],r['actions']);v=f.state.vector;print(r['seed'],f.page,v[3:10],[(REL[i],n) for i,n in relics(v)],[(d['kind_name'],d['parameters'],REL.get(int(d['parameters'][0])) if d['kind']==2 else '') for d in e._source._current.choice_metadata['choices']],flush=True)
