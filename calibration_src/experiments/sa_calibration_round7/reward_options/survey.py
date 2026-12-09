import gzip,json
from concurrent.futures import ProcessPoolExecutor
from collections import Counter
from pathlib import Path
from .. import orb_cards as old
from ..death_family.verify import step
from ..wall.verify import legal
from ..reward_family.belt_survey import permissions
from ..shop_range.audit import REL,POT
from ..event_results.session import relics
from experiments.sa_calibration_round6.reference import write
HERE=Path(__file__).resolve().parent
GAPS={'native_reward_legal_oracle_partial','native_neow_reward_inventory_controls_unverified','inventory_or_claim_actions_unverified',
      'source_bound_simple_chest','other_inputs_not_independently_enumerated'}
def runs():
    return [r for fp in sorted((HERE.parent/'runs/discovery-300-v29').glob('shard*.gz')) for r in map(json.loads,gzip.open(fp,'rt')) if GAPS.intersection(r['action_gap_counts'])]
def sample(r):
    e=old.make_engine();s=old.make_session(e);f=s.reset(r['seed']);rows=[]
    for j,a in enumerate(r['actions']):
        if GAPS.intersection(f.action_gaps):
            v=f.state.vector;owner=e._inner.delegate._reward;name=type(owner).__module__+'.'+type(owner).__name__
            may=permissions(f) if f.page in ('CARD_REWARD','COMBAT_REWARD') else None
            rows.append(dict(i=j,act=v[4],floor=v[3],room=v[8],page=f.page,owner=name,gaps=f.action_gaps,legal=legal(f),expected=sorted(may) if may is not None else None,
                held=[REL[k] for k,n in relics(v)],belt=[POT[int(p)] if p else None for p in v[17:17+int(v[16])]],
                offers=[tuple(map(int,v[z:z+6])) for z in range(322,706,6) if v[z]],outcome=r['reason']))
        f=step(s,f,a)
    return dict(seed=r['seed'],rows=rows)
if __name__=='__main__':
    games=runs()
    with ProcessPoolExecutor(3) as pool:data=list(pool.map(sample,games))
    write(HERE/'V29.json',data)
    print(len(data),Counter((r['owner'].split('.')[-1],r['page'],int(r['room'])) for g in data for r in g['rows']).most_common(20),flush=True)
