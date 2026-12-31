from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from ..special_loot import fixed
from ..special_loot.verify import legal,step,events
from ..combat_rewards.survey import read,write
from .. import first_act_bosses as base
from ..death_family.session import r3
from ..death_family.thief_rewards.observation.build import observer
import json,gzip

HERE=Path(__file__).resolve().parent
ROWS=read(HERE.parent/'special_loot/FRONTIERS_505ff29a1.json')
THIEVES=[x['seed'] for x in ROWS if sum(r[0]==4 for r in x['rows'])==2]
CHESTS=[x['seed'] for x in ROWS if x['post'][5]==6]


def run(row):
    e=base.make_engine();s=base.make_session(e);f=s.reset(row['seed'])
    for a in row['actions'][:-1]:f=step(s,f,a)
    core=e._source._env;w=r3.ordinary.observer().inspect(core);v=f.state.vector
    ids=tuple(int(v[i]) for i in range(993,1253,52))
    coins=observer().values(core,f.engine_steps,ids)
    f=step(s,f,row['actions'][-1]);after=r3.ordinary.observer().inspect(core)
    return dict(seed=row['seed'],before=w,after=after,coins=list(coins),rows=next(x['rows'] for x in ROWS if x['seed']==row['seed']),
                inventory=events.relics(v))


if __name__=='__main__':
    cases=[r for r in map(json.loads,gzip.open(fixed.V14,'rt')) if r['seed'] in THIEVES]
    with ProcessPoolExecutor(max_workers=2) as pool:res=list(pool.map(run,cases))
    write(HERE/'PURSE_WITNESSES.json',res)
    for r in res:print(r['seed'],[(m['id'],m['hp']) for m in r['before']['rows']],r['coins'],r['rows'][:2])
