from concurrent.futures import ProcessPoolExecutor
import gzip,json
from pathlib import Path
from experiments.sa_calibration_round6.reference import write
from ... import city_inventory
from ...shop_range.audit import REL,POT
from ...wall.verify import legal
from ...death_family.verify import to
from ...event_results.session import relics
from ..extra import session as extra
from ...grids.verify import step
from ...later_combat_rewards import session as later
HERE=Path(__file__).resolve().parent
def cases():
    return [(p.name,r) for p in sorted((HERE.parent.parent/'runs/discovery-late-10000-v39').glob('shard-*.gz'))
            for r in map(json.loads,gzip.open(p,'rt')) if r['page']=='REWARD_UNVERIFIED']
def make_engine():return extra.install(city_inventory.make_engine())
def make_session(engine):
    s=city_inventory.make_session(engine);old=s.project;s.project=lambda f:extra.project(old(f),engine)
    return s
def job(task):
    name,r=task;e=make_engine();s=make_session(e);f=s.reset(r['seed'])
    ev=None
    for a in r['actions']:
        b=f.state.vector
        if b[6]==1:ev=b[3],b[9]
        f=step(s,f,a)
    raw=e._source._current;v=f.state.vector;obs=later.money.combat.r3.ordinary.observer().inspect(e._source._env)
    return dict(file=name,seed=r['seed'],prefix=len(r['actions']),page=f.page,legal=legal(f),v=v[:26],old=b[:26],ev=ev,
                enemies=[(m['id'],m['hp'],m['escaping']) for m in obs['rows']],held=[(REL[k],n) for k,n in relics(v)],
                rows=[(d['kind_name'],d['parameters'],d['legal']) for d in raw.choice_metadata['choices']])
def main():
    path=HERE/'SURVEY.json';prior=json.loads(path.read_text()) if path.exists() else []
    seen={r['seed'] for r in prior}
    with ProcessPoolExecutor(3) as pool:
        results=list(pool.map(job,[r for r in cases() if r[1]['seed'] not in seen]))
    write(path,prior+results)
    for r in results:print(r['seed'],r['page'],r['v'][3:10],r['ev'],r['enemies'],r['held'],r['rows'],flush=True)
if __name__=='__main__':main()
