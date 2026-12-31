"""Replay every death-tagged frozen endpoint via the current public policy, without advancing beyond it."""
from collections import deque
import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
from functools import lru_cache
from experiments.policy_event_integration.session import load_extension
from silent_env.silent_a20 import PolicyEngine,make_session
HERE=Path(__file__).resolve().parent
SOURCE=HERE.parent/'compact_silent_a20/paid_upgrade'
BUILD=HERE/'build/fd488bfe-3175-4252-b7de-ed6712b9e46f/BUILD.json'
PIN='2be874e82d9902baf88d72494bc2e62ee5cc6a234cf424b2fc07c17c8c7e9c52'
GROUPS='DIAGNOSTIC HOLDOUT PREVIOUS_UNSEEN REPEAT LAST_FRESH FRESH'.split()
read=lambda p:json.loads(p.read_bytes())

@lru_cache(maxsize=1)
def observer():return load_extension(BUILD,PIN)

def trace(pair):
    stop,run=pair
    engine=PolicyEngine();s=make_session(engine);f=s.reset(run['seed'])
    recent=deque(maxlen=6)
    for a in run['actions']:
        v=f.state.vector; old=None
        if v[7]:
            old=observer().inspect(engine._source._env)
            old=dict(rows=old['rows'],turn=old['turn'],energy=v[901],floor=v[3],
                     vulnerable=v[913],queued=old['queue'],hand=[engine._source._backend.CARD_IDS[int(v[k])-1] for k in range(1253,1313,6) if v[k]],
                     page=f.page,source_selection=engine._source._current.choice_metadata['selection'].get('task_name'))
        recent.append([a,old])
        f=s.step(a,frame_id=f.frame_id,action_version=f.action_version)
    assert f.page==stop['page'] and list(f.action_gaps)==stop['gaps'] and not any(f.supported_actions)
    n=observer().inspect(engine._source._env);assert n['steps']==f.engine_steps
    v=f.state.vector;raw=engine._source._current
    active=[i for i in range(0,146) if raw.backend_mask[i]]
    assert len(active)==stop['legal_backend_count']
    return dict(seed=run['seed'],gaps=f.action_gaps,floor=stop['floor'],room=stop['room'],actions=len(run['actions']),backend=n,
                history=list(recent),page=f.page,selection=raw.choice_metadata['selection'].get('task_name'),backend_legal=active,
                observed_rows=[[int(x) for x in v[i:i+52]] for i in range(993,1253,52) if v[i]])
def files(batch):
    if batch not in ('choice_receipts','paid_upgrade'):raise ValueError(batch)
    return SOURCE.parent/batch, GROUPS+(['EXTENDED'] if batch=='choice_receipts' else []), ('FINAL_' if batch=='choice_receipts' else '')

def collect(batch):
    source,groups,_=files(batch)
    all_stops=read(source/'OTHER_STOPS.json')['rows']
    cases={r['seed']:r for r in all_stops if 'death_boundary_unknown' in r['gaps']}
    runs=[r for g in groups for r in read(source/(g+'.json'))['runs'] if r['seed'] in cases]
    assert len(runs)==len(cases)==len({r['seed'] for r in runs})
    with ProcessPoolExecutor(3) as pool: rows=list(pool.map(trace,((cases[r['seed']],r) for r in runs)))
    return dict(batch=batch,archive_sha256=sha256((source/'OTHER_STOPS.json').read_bytes()).hexdigest(),
                all_stops=len(all_stops),death_tagged=len(rows),other_stops=len(all_stops)-len(rows),rows=rows,
                training_eligible=False,new_native_launches=0)
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--batch',default='choice_receipts');batch=parser.parse_args().batch
    result=collect(batch);(HERE/(files(batch)[2]+'REPLAY.json')).write_text(json.dumps(result,indent=2)+'\n');print(len(result['rows']))
