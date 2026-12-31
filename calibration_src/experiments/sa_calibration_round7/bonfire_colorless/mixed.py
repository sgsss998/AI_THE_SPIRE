"""Locate still-unbound non-shop choice screens in the completed v46 mixed development shards."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import gzip,json
from pathlib import Path
from experiments.action193_grid.session import witness
from experiments.sa_calibration_round6.reference import write,sha
from .. import sentry_receipts as current
from ..grids.verify import step
from ..shop_range.audit import POT,REL
from .verify import HERE,keys
TARGETS={'permanent_grid_task_origin_or_occurrence_binding_unverified','combat_selection_inventory_unverified',
         'occupied_smith_inventory_controls_not_exhaustively_checked','remaining_grid_inventory_actions_unverified',
         'remaining_grid_potion_or_rest_cancel','unverified_potion_on_elite_skill_picker','combat_offer_inventory_actions_unverified',
         'unresolved_choice_boundary:Env.matchSeen.public_grid','wall_potion_controls_unverified','wheel_potion_choices_unverified'}
def jobs(directory):
    for p in sorted(directory.glob('shard-*.gz')):
        for row in map(json.loads,gzip.open(p,'rt')):
            if (set(row['action_gap_counts']) & TARGETS or row['reason']=='unsupported' and row['page'] in ('SETUP_HAND','R7_COMBAT_SINGLE_HAND','LIQUID_MEMORIES_DISCARD')):
                yield p.name,row
def physical(e,f):
    v=f.state.vector;raw=e._raw; env=e._source._env
    grid=witness().describe(env) if v[6]==4 else None
    picker=getattr(e,'_r7_picker',None)
    return dict(page=f.page,act=int(v[4]),floor=int(v[3]),room=int(v[8]),event=int(v[9]),data=list(v[26:29]),
                slots=(list(map(list,grid['rows'])) if grid and grid['active'] else None),
                picker=picker.label if picker else None,held=[REL.get(v[i],str(v[i])) for i in range(32,112,2) if v[i]],
                belt=[POT.get(x) for x in v[17:17+int(v[16])]],legal=keys(f),gaps=list(f.action_gaps),choices=[
                    [x['kind_name'],x['parameters'][0:3],x.get('card_identity',{}).get('native_id')] for x in raw.choice_metadata['choices']])
def probe(task):
    shard,r=task;e=current.make_engine();s=current.make_session(e);f=s.reset(r['seed'])
    found=[];previous=None;before=None
    for j,a in enumerate([*r['actions'],None]):
        gap=tuple(sorted(set(f.action_gaps)&TARGETS))
        if (gap and previous!=(gap,f.page,f.engine_steps)) or (a is None and not f.done and not keys(f)):
            found.append(dict(step=j,prior=before,now=physical(e,f)))
        previous=(gap,f.page,f.engine_steps)
        if a is None:break
        if not f.supported_actions[a]:
            found.append(dict(step=j,old_action_unavailable=a,now=physical(e,f)));break
        v=f.state.vector;before=dict(page=f.page,action=a,room=int(v[8]),event=int(v[9]),floor=int(v[3]))
        f=step(s,f,a)
    return dict(shard=shard,seed=r['seed'],strategy=r['strategy'],prior_gaps={k:n for k,n in r['action_gap_counts'].items() if k in TARGETS},
                natural_prefix=len(r['actions']),replayed=j,prior_reason=r['reason'],prior_page=r['page'],cases=found)
def main():
    d=HERE.parent/'runs/discovery-mix-1000-v46'
    shards={p.name:sha(p) for p in sorted(d.glob('shard-*.gz'))}
    with ProcessPoolExecutor(3) as pool:
        data=list(pool.map(probe,jobs(d)))
    write(HERE/'MIXED.json',dict(parent=current.__name__,shards=shards,records=data))
    print(len(data),Counter((q['now']['page'],tuple(q['now']['gaps'])) for x in data for q in x['cases']))
if __name__=='__main__':main()
