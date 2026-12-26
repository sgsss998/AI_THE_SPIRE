from concurrent.futures import ProcessPoolExecutor
from collections import Counter
import gzip,json
from pathlib import Path
from experiments.sa_calibration_round6.reference import write,read,sha
from ... import timed_inventory as old
from ...grids.verify import step
from ...shop_range.audit import POT,REL
from ..verify import HERE as BASE,keys
HERE=Path(__file__).resolve().parent
BATCH=BASE.parent/'runs/discovery-mix-1000-v54'
TARGET={'hand_belt_effect_or_target_unverified','additional_hand_replacement_unverified','combat_selection_inventory_unverified','unverified_potion_on_elite_skill_picker','setup_optional_controls_outside_observed_scope'}
def replay(row):
    e=old.make_engine();s=old.make_session(e);f=s.reset(row['seed']);found=[]
    for j,a in enumerate([*row['actions'],None]):
        if TARGET.intersection(f.action_gaps):
            raw=e._raw;v=f.state.vector;sel=raw.choice_metadata['selection']
            found.append(dict(step=j,page=f.page,task=sel['task_name'],act=v[4],floor=v[3],selected=int(v[28]),gaps=f.action_gaps,legal=keys(f),
                belt=[POT.get(n) for n in v[17:17+int(v[16])]],relics=[REL[n] for n in v[32:112:2] if n],cards=len(raw.choice_metadata['choices']),
                hand_task=raw.hand_order.active,hand_origin=bool(getattr(e,'_r7_skill_grid',None)),previous=row['actions'][max(0,j-2):j]))
        if a is None or not f.supported_actions[a]:break
        f=step(s,f,a)
    return dict(seed=row['seed'],strategy=row['strategy'],cases=found)
def run():
    shards=sorted(BATCH.glob('shard-*.gz'))
    for f in shards:
        out=HERE/(f.stem.split('.')[0]+'.json')
        if out.exists() and read(out)['sha256']==sha(f):continue
        with gzip.open(f,'rt') as stream:rows=[r for r in map(json.loads,stream) if TARGET.intersection(r['action_gap_counts'])]
        with ProcessPoolExecutor(2) as workers:data=list(workers.map(replay,rows))
        write(out,dict(source=f.name,sha256=sha(f),rows=data))
        print(f.name,len(rows),Counter((g['page'],g['task'],tuple(g['belt'])) for r in data for g in r['cases']),flush=True)
if __name__=='__main__':run()
