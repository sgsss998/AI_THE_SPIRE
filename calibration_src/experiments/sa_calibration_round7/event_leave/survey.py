from concurrent.futures import ProcessPoolExecutor
from collections import Counter
from pathlib import Path
import json,gzip
from experiments.sa_calibration_round6.reference import write,sha
from experiments.sa_calibration_round7 import combat_instances
from experiments.sa_calibration_round7.death_family.verify import step
from experiments.sa_calibration_round7.wall.verify import legal
from experiments.sa_calibration_round7.shop_range.audit import POT
from experiments.public_event_values.projection import IDS
HERE=Path(__file__).resolve().parent
FOLDER=HERE.parent/'runs/discovery-replay-v19'
GAPS={'native_event_leave_evidence_temporal_only','event_result_full_mask_unverified'}
NAMES={v+1:n for n,v in IDS.items()}
def inputs():
    files=sorted(FOLDER.glob('shard-*.gz'))[:8]
    return [r for f in files for line in gzip.open(f,'rt') if GAPS.intersection((r:=json.loads(line))['action_gap_counts'])]
def one(r):
    e=combat_instances.make_engine();s=combat_instances.make_session(e);f=s.reset(r['seed']);points=[]
    total=sum(n for g,n in r['action_gap_counts'].items() if g in GAPS)
    for i,a in enumerate(r['actions']):
        if f.page=='EVENT_RESULT' and GAPS.intersection(f.action_gaps):
            v=f.state.vector
            points.append(dict(index=i,name=NAMES[v[9]],gaps=f.action_gaps,previous=r['actions'][i-1],legal=legal(f),
                               belt=[POT.get(k,'-') for k in v[17:17+int(v[16])]]))
            if len(points)==total:break
        f=step(s,f,a)
    assert len(points)==total
    return dict(seed=r['seed'],policy=r['strategy'],points=points)
if __name__=='__main__':
    runs=inputs()
    with ProcessPoolExecutor(max_workers=3) as pool:results=list(pool.map(one,runs))
    pts=[p for r in results for p in r['points']]
    print(len(results),len(pts),Counter(p['name'] for p in pts),Counter(p['name'] for p in pts if any(k!='-' for k in p['belt'])))
    write(HERE/'BASELINE.json',dict(shards={p.name:sha(p) for p in sorted(FOLDER.glob('shard-*.gz'))[:8]},games=results))
