from concurrent.futures import ProcessPoolExecutor
from collections import Counter
import gzip,json
from ...advanced_choices.survey import GROUP
from experiments.sa_calibration_round6.reference import write
from ...death_family.verify import step
from ...wall.verify import legal
from ...event_results.session import relics
from ...shop_range.audit import REL,POT
from ...reward_family.belt_survey import permissions
from ..encounters import build
from .survey import HERE

def jobs():
    for campaign in ['discovery-late-10000-v39','discovery-strong-1000-v36']:
        for file in sorted((HERE.parent.parent/'runs'/campaign).glob('shard-*.gz')):
            if campaign.endswith('v36') and file.name[6:10] not in ('0006','0007','0008'):continue
            for r in map(json.loads,gzip.open(file,'rt')):
                if GROUP.intersection(r['action_gap_counts']):yield campaign,r
def probe(task):
    batch,r=task;e=build.make_engine();s=build.make_session(e);f=s.reset(r['seed']);rows=[]
    for i,a in enumerate(r['actions']):
        if GROUP.intersection(f.action_gaps):
            v=f.state.vector;owner=e._inner.delegate._reward;may=permissions(f) if f.page in ('COMBAT_REWARD','CARD_REWARD') else None
            raw=e._source._current
            rows.append(dict(i=i,gaps=f.action_gaps,page=f.page,owner=type(owner).__module__+'.'+type(owner).__name__,room=v[8],floor=v[3],legal=legal(f),
                expected=sorted(may) if may is not None else None,held=[REL[k] for k,n in relics(v)],belt=[POT.get(n) for n in v[17:17+int(v[16])]],
                visible=[v[j:j+6] for j in range(322,706,6) if v[j]],source=[(d['kind_name'],d['parameters'],d['legal']) for d in raw.choice_metadata['choices']]))
        try:f=step(s,f,a)
        except Exception as err:return dict(batch=batch,seed=r['seed'],rows=rows,interrupted=dict(i=i,error=str(err)))
    return dict(batch=batch,seed=r['seed'],rows=rows)
if __name__=='__main__':
    target=HERE/'MENUS.json';prior=json.loads(target.read_text()) if target.exists() else []
    seen={(r['batch'],r['seed']) for r in prior}
    with ProcessPoolExecutor(3) as pool:data=list(pool.map(probe,(t for t in jobs() if (t[0],t[1]['seed']) not in seen)))
    write(target,prior+data)
    print(Counter((r['owner'].split('.')[-1],r['page'],r['room'],','.join(r['gaps'])) for game in prior+data for r in game['rows']).most_common(30))
