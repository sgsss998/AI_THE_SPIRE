from concurrent.futures import ProcessPoolExecutor
from collections import Counter
from pathlib import Path
import gzip,json
from ... import timed_library as base
from ..verify import keys
from ...grids.verify import step
from ...shop_range.audit import POT,REL
from experiments.sa_calibration_round6.reference import write,sha,read
from . import candidate,examples,survey
CANDIDATE=candidate.wrap(base,base.checks)
SCOPE=survey.TARGET|{'setup_potion_controls_unverified'}
def check(r):
    e=CANDIDATE.make_engine();s=CANDIDATE.make_session(e);f=s.reset(r['seed']);interesting=[]
    for j,a in enumerate([*r['actions'],None]):
        if SCOPE.intersection(f.action_gaps):
            raw=e._raw
            interesting.append(dict(index=j,task=raw.choice_metadata['selection']['task_name'],cap=raw.choice_metadata['selection']['pick_count'],
                selected=raw.hand_order.selected if raw.hand_order.active else [],page=f.page,gaps=f.action_gaps,legal=keys(f),belt=[POT.get(x) for x in f.state.vector[17:22] if x],
                relics=[REL.get(x) for x in f.state.vector[32:112:2] if x],physical_rows=len(raw.choice_metadata['choices'])))
        if a is None or not f.supported_actions[a]:break
        f=step(s,f,a)
    return dict(seed=r['seed'],source_actions=len(r['actions']),replayed=j,old=r['action_gap_counts'],remaining=interesting)
def main():
    batch=examples.HERE.parents[1]/'runs/discovery-mix-10000-v57'
    for path in sorted(batch.glob('shard-*.gz')):
        dst=examples.HERE/('v57-'+path.stem.split('.')[0]+'.json')
        if dst.exists() and read(dst)['source_hash']==sha(path):continue
        with gzip.open(path,'rt') as z:rows=[r for r in map(json.loads,z) if SCOPE.intersection(r['action_gap_counts'])]
        with ProcessPoolExecutor(2) as w:result=list(w.map(check,rows))
        write(dst,dict(source=path.name,source_hash=sha(path),results=result))
if __name__=='__main__':main()
