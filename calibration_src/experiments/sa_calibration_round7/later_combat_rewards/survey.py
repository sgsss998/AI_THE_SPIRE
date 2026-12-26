from concurrent.futures import ProcessPoolExecutor
import gzip,json
from pathlib import Path
from .. import hidden_enemy_moves as v35
from ..death_family.verify import to,step
from ..shop_range.audit import REL,POT
from ..event_results.session import relics
from ..reward_family import returned_gold as purse
from experiments.sa_calibration_round6.reference import write
HERE=Path(__file__).resolve().parent
def records():
    path=HERE.parent/'runs/discovery-strong-40-v35'
    return [r for p in path.glob('shard-*.gz') for r in map(json.loads,gzip.open(p,'rt')) if r['page']=='REWARD_UNVERIFIED']
def run(r):
    e,s,f=to(v35,r['seed'],r['actions'][:-1]);v=f.state.vector;prior=purse.combat.r3.ordinary.observer().inspect(e._source._env)
    f=step(s,f,r['actions'][-1]);w=f.state.vector
    rd=e._source._current.choice_metadata['choices']
    return dict(seed=r['seed'],prefix=len(r['actions']),floor=w[3],hp=w[:3],pre_hp=v[:3],hold=[(REL[i],n) for i,n in relics(v)],post=[(REL[i],n) for i,n in relics(w)],
                raw=[(x['kind_name'],*x['parameters']) for x in rd],belt=[POT.get(x) for x in w[17:17+int(w[16])]],monsters=[(x['id'],x['hp']) for x in prior['rows']])
if __name__=='__main__':
    with ProcessPoolExecutor(2) as pool:rows=list(pool.map(run,records()))
    write(HERE/'SOURCES.json',rows)
    for r in rows:print(r)
