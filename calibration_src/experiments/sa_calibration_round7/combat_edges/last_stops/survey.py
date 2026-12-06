from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from collections import Counter
import gzip,json
from experiments.sa_calibration_round7 import first_act_bosses as baseline
from experiments.sa_calibration_round7.episode import snapshot
from experiments.sa_calibration_round7.death_family import session as old
from experiments.sa_calibration_round7.death_family.verify import deep,step
from .. import survey

HERE=Path(__file__).resolve().parent
REF=HERE.parents[1]/'regression/22e458961fda14b4ff0506bdf674829c403b2187f587cc8345beecdc929ad198'
def rows():
    data=survey.read(REF/'RESULT.json')
    assert data['archive_sha256']==survey.sha(REF/'games.jsonl.gz')
    return [r for line in gzip.open(REF/'games.jsonl.gz') if 'death_boundary_unknown' in (r:=json.loads(line))['cause']]

def page(s):
    while not isinstance(s,old.r3.TransitionSession):
        s=next((v for n,v in vars(s).items() if n in ('delegate','base','owner','_owner')),None)
        if s is None:raise ValueError('Missing owned combat transition')
    return s.pages

def state(e,s,f):
    p=page(s);src=p._source;raw=e._source._current;w=old.r3.ordinary.observer().inspect(e._source._env)
    return dict(public=snapshot(f),inner=snapshot(src),ordinary=old.casualties(src,w),witness=w,view_source=type(p).__name__,
        gifts=dict(potions=list(f.state.vector[16:22]),relics=list(f.state.vector[32:32+2*int(f.state.vector[23])])),
        public_hand=[(j,deep.norm(e._source._backend.CARD_IDS[int(f.state.vector[i])-1]),f.state.vector[i+1:i+6]) for j,i in enumerate(range(1253,1313,6)) if f.state.vector[i]],
        phase=p.phase,physical=[(a.policy_id,a.simulator_id,a.operation) for a in raw.bindings],
        core_legal=[i for i,x in enumerate(raw.backend_mask) if x],choice=json.loads(json.dumps(raw.choice_metadata,default=dict)),
        hand=dict(active=raw.hand_order.active,remaining=raw.hand_order.remaining,selected=raw.hand_order.selected))

def run_one(r):
    e=baseline.make_engine();s=baseline.make_session(e);f=s.reset(r['seed']);prior=None
    for i,aid in enumerate(r['actions']):
        if aid not in deep.allowed(f):return dict(seed=r['seed'],prefix=len(r['actions']),first_changed=i,current=state(e,s,f))
        if i==len(r['actions'])-1:prior=state(e,s,f)
        f=step(s,f,aid)
    return dict(seed=r['seed'],legacy_causes=r['cause'],prefix=r['actions'],current=state(e,s,f),before=prior)

def run():
    rs=rows()
    with ProcessPoolExecutor(2) as pool:out=list(pool.map(run_one,rs))
    return dict(version=baseline.interface_signature().metadata(),source=survey.sha(REF/'games.jsonl.gz'),rows=out)

if __name__=='__main__':
    d=run();survey.write(HERE/'SURVEY.json',d)
    print([(r['seed'],r['current']['public']['gaps'],r['current']['witness']['input'],[(x['id'],x['hp'],x['powers']) for x in r['current']['witness']['rows']],r['current']['choice']['selection']['task_name']) for r in d['rows']])
