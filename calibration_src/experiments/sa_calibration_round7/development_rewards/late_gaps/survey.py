from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import json
from experiments.sa_calibration_round6.reference import write
from ...wall.verify import legal
from ...grids.verify import step
from ...shop_range.audit import REL,POT
from ...event_results.session import relics
from ...later_combat_rewards import session as later
from ..encounters import build, survey as new
from .. import survey as old
HERE=Path(__file__).resolve().parent
def cases():return [('v39',p,r) for p,r in new.cases()]+[('v36',p,r) for p,r in old.cases()]
def job(spec):
    family,path,r=spec
    e=build.make_engine();s=build.make_session(e);f=s.reset(r['seed']);event=None
    try:
        for a in r['actions']:
            b=f.state.vector
            if b[6]==1:event=b[3],b[9]
            f=step(s,f,a)
    except Exception as err:
        return dict(family=family,file=path,seed=r['seed'],error=str(err),page=f.page)
    v=f.state.vector;raw=e._source._current;obs=later.money.combat.r3.ordinary.observer().inspect(e._source._env)
    return dict(family=family,file=path,seed=r['seed'],prefix=len(r['actions']),page=f.page,gaps=f.action_gaps,actions=legal(f),v=v[:26],before=b[:26],event=event,
                bodies=[(m['id'],m['hp'],m['escaping']) for m in obs['rows']],held=[(REL[k],n) for k,n in relics(v)],
                belt=[POT.get(x) for x in v[17:17+int(v[16])]],offers=[(d['kind_name'],REL.get(d['parameters'][0]) if d['kind_name']=='RELIC' else d['parameters'],d['legal']) for d in raw.choice_metadata['choices']])
def main():
    path=HERE/'SURVEY.json';prior=json.loads(path.read_text()) if path.exists() else []
    ids={(r['family'],r['seed']) for r in prior}
    with ProcessPoolExecutor(3) as pool:rows=list(pool.map(job,[spec for spec in cases() if (spec[0],spec[2]['seed']) not in ids]))
    write(path,prior+rows)
    for r in rows:
        if not r.get('actions') or r.get('gaps'):print(r,flush=True)
if __name__=='__main__':main()
