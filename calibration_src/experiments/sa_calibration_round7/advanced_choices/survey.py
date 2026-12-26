"""Classify the exact remaining menus of V32 archived routes under the V33 fixes."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import gzip,json
from pathlib import Path
from experiments.sa_calibration_round6.reference import write
from .. import books_and_gifts as v33
from ..death_family.verify import step
from ..wall.verify import legal
from ..event_results.session import relics
from ..shop_range.audit import REL,POT
from ..reward_family.belt_survey import permissions

HERE=Path(__file__).resolve().parent
GROUP={'native_reward_legal_oracle_partial','inventory_or_claim_actions_unverified','source_bound_simple_chest','other_inputs_not_independently_enumerated'}
def records():
    return [r for p in sorted((HERE.parent/'runs/discovery-300-v32').glob('shard-*.gz')) for r in map(json.loads,gzip.open(p,'rt')) if GROUP.intersection(r['action_gap_counts'])]
def replay(r):
    e=v33.make_engine();s=v33.make_session(e);f=s.reset(r['seed']);rows=[]
    for j,a in enumerate(r['actions']):
        if GROUP.intersection(f.action_gaps):
            v=f.state.vector;owner=e._inner.delegate._reward
            may=permissions(f) if f.page in ('COMBAT_REWARD','CARD_REWARD') else None
            rows.append(dict(i=j,page=f.page,owner=type(owner).__module__+'.'+type(owner).__name__,gaps=f.action_gaps,legal=legal(f),
             expected=sorted(may) if may is not None else None,room=v[8],held=[(REL[i],v) for i,v in relics(v)],
             belt=[POT.get(int(n)) for n in v[17:17+int(v[16])]],offers=[tuple(map(int,v[k:k+6])) for k in range(322,706,6) if v[k]]))
        if not f.supported_actions[a]:break
        f=step(s,f,a)
    return dict(seed=r['seed'],old_reason=r['reason'],progress=j+1,n=len(r['actions']),rows=rows)
if __name__=='__main__':
    with ProcessPoolExecutor(3) as pool:results=list(pool.map(replay,records()))
    write(HERE/'SOURCES.json',results)
    print(Counter((x['page'],x['owner'].split('.')[-1]) for r in results for x in r['rows']).most_common())
