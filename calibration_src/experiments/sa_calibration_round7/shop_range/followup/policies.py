"""Compare actual policy routes after widening store options, on new discovery seeds."""
from concurrent.futures import ProcessPoolExecutor
from collections import Counter
from experiments.sa_calibration_round7.episode import _run
from experiments.sa_calibration_round7.oracles import physical
from experiments.sa_calibration_round6.reference import write
from . import development,candidate

def row(r):
    now,_=_run(r['seed'],r['strategy'],2000,candidate,physical)
    key=lambda game:dict(outcome=game['reason'],floor=game['engine_floor'],steps=len(game['actions']),shop=game['action_gap_counts'].get(development.audit.GAP,0))
    first=next((i for i,(a,b) in enumerate(zip(r['actions'],now['actions'])) if a!=b),None)
    return dict(seed=r['seed'],strategy=r['strategy'],old=key(r),new=key(now),first_different_action=first,
                old_action=None if first is None else r['actions'][first],new_action=None if first is None else now['actions'][first])
if __name__=='__main__':
    seeds=development.select()[1]
    with ProcessPoolExecutor(max_workers=2) as pool:results=list(pool.map(row,seeds))
    groups={}
    for k in ('fixed','survival','explore'):
        group=[r for r in results if r['strategy']==k];groups[k]={'games':len(group),'different_route':sum(r['first_different_action'] is not None for r in group)}
        for side in ('old','new'):
            groups[k][side]={'outcomes':Counter(r[side]['outcome'] for r in group),'shop_partial_decisions':sum(r[side]['shop'] for r in group),'floor_sum':sum(r[side]['floor'] for r in group)}
    print(groups);write(development.HERE/'POLICIES.json',dict(groups=groups,results=results))
