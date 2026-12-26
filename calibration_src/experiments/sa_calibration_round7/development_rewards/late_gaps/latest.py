from concurrent.futures import ProcessPoolExecutor
from datetime import datetime,timezone
from collections import Counter
import json
from experiments.sa_calibration_round6.reference import write,sha
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from ..encounters import survey as new
from .. import survey as old
from . import late_build,survey
from .survey import HERE
def probe(task):
    return _local_dependencies(survey.job,build=late_build)(task)
def main():
    batches={'v39':'discovery-late-10000-v39','v36':'discovery-strong-1000-v36'}
    files={k:sorted((HERE.parent.parent/'runs'/v).glob('shard-*.gz')) for k,v in batches.items()}
    selection=[t for t in survey.cases() if t[1] in {p.name for p in files[t[0]]}]
    with ProcessPoolExecutor(3) as p:data=list(p.map(probe,selection))
    code={name:sha(HERE/(name+'.py')) for name in ('coin_escape','elite_bottle','box_boss','box_purses','box_ecto','wheel_purses','menus','keys')}
    report=dict(created=datetime.now(timezone.utc).isoformat(),sources=code,shards={k:[(p.name,sha(p)) for p in v] for k,v in files.items()},cases=data)
    dest=HERE/('LOOT_'+str(len(files['v39']))+'_SHARDS.json');write(dest,report)
    print(len(files['v36']),len(files['v39']),Counter((r['family'],r['page']) for r in data))
    for r in data:
        if not r.get('actions') or r.get('gaps'):print('unresolved',r['family'],r['seed'],r.get('error'),r.get('v',[])[:10],r.get('held'),r.get('offers'))
if __name__=='__main__':main()
