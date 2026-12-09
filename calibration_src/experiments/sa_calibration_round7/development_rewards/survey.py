from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import gzip,json
from experiments.sa_calibration_round6.reference import write
from ..death_family.verify import to,step
from ..event_results.session import relics
from ..shop_range.audit import REL,POT
from ..wall.verify import legal
from . import candidate
HERE=Path(__file__).resolve().parent
def cases():
    files=sorted((HERE.parent/'runs/discovery-strong-1000-v36').glob('shard-*.gz'))
    return [(p.name,r) for p in files for r in map(json.loads,gzip.open(p,'rt')) if r['page']=='REWARD_UNVERIFIED']
def job(entry):
    filename,r=entry;e,s,f=to(candidate,r['seed'],r['actions']);v=e._source._current.raw_base
    return dict(seed=r['seed'],prefix=len(r['actions']),file=filename,floor=v[3],room=v[8],page=f.page,gaps=f.action_gaps,actions=legal(f),
        hold=[(REL[k],n) for k,n in relics(v)],belt=[POT.get(x) for x in v[17:17+int(v[16])]],
        offers=[(x['kind_name'],REL.get(x['parameters'][0]) if x['kind_name']=='RELIC' else x['parameters']) for x in e._source._current.choice_metadata['choices']])
if __name__=='__main__':
    old=json.loads((HERE/'V36.json').read_text()) if (HERE/'V36.json').is_file() else []
    covered={r['seed'] for r in old};tasks=[r for r in cases() if r[1]['seed'] not in covered]
    with ProcessPoolExecutor(3) as pool:rows=list(pool.map(job,tasks))
    write(HERE/'V36.json',old+rows)
    for r in rows:print(r['seed'],r['page'],r['hold'],r['offers'])
