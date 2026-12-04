"""Fork each newly public control from the actual previous seed and action prefix."""
from concurrent.futures import ProcessPoolExecutor
from collections import Counter
from experiments.sa_calibration_round6.reference import read,write,sha
from experiments.sa_calibration_round7.death_family.verify import to,step
from experiments.sa_calibration_round7.wall.verify import legal
from silent_env.runtime import StaleFrameError
from . import candidate,audit,session
from .audit import HERE

def delta():
    r0=read(HERE/'BASELINE.json');r1=read(HERE/'CANDIDATE.json')
    orig={r['seed']:r for r in audit.inputs()};jobs=[]
    for old,new in zip(r0,r1,strict=True):
        assert old['seed']==new['seed'] and len(old['cases'])==len(new['cases'])
        for a,b in zip(old['cases'],new['cases'],strict=True):
            assert (a['step'],a['page'],a['action'],a['held'],a['belt'])==(b['step'],b['page'],b['action'],b['held'],b['belt'])
            assert set(a['legal'])<=set(b['legal']) and not(a['complete'] and not b['complete'])
            for action in sorted(set(b['legal'])-set(a['legal'])):
                jobs.append((old['seed'],orig[old['seed']]['actions'][:b['step']],a['page'],action))
    return jobs

def one(job):
    seed,history,page,action=job
    e,s,before=to(candidate,seed,history)
    inner=e._inner
    op,slot=inner._commands[action]
    raw=inner._parent.state.vector;old=tuple(raw)
    item=audit.POT[old[17+slot]] if op=='r7_drink' else audit.REL[session.row_at(old,slot)[1]] if op=='r7_relic' else audit.POT[session.row_at(old,slot)[1]]
    assert before.page==page
    after=step(s,before,action)
    new=inner._parent.state.vector
    if op=='r7_sozu':assert old==new and before.engine_steps==after.engine_steps
    elif op=='r7_relic':assert session.bought(old,new,slot) and before.engine_steps+1==after.engine_steps
    else:assert op=='r7_drink' and session.drank(old,new,slot) and before.engine_steps+1==after.engine_steps
    assert after.page==page and before.frame_id!=after.frame_id
    try:
        s.step(action,frame_id=before.frame_id,action_version=before.action_version)
    except StaleFrameError:pass
    else:raise AssertionError('Used the purchase receipt twice')
    onward=step(s,after,178 if page=='SHOP_SCREEN' else 171)
    assert onward.page=='SHOP_ROOM' if page=='SHOP_SCREEN' else onward.state.vector[6]==5
    return dict(seed=seed,step=len(history),page=page,action=action,op=op,slot=slot,item=item,
        quoted=old[322+6*slot+3] if op!='r7_drink' else None,gold=(old[2],new[2]),hp=(old[:2],new[:2]),potion_capacity=(old[16],new[16]),
        potions=(old[17:22],new[17:22]),obtained_relic=session.relics(new)[-1] if op=='r7_relic' else None,continued=onward.page)

if __name__=='__main__':
    jobs=delta()
    with ProcessPoolExecutor(max_workers=3) as pool:results=list(pool.map(one,jobs))
    basics=[c for r in read(HERE/'BASELINE.json') for c in r['cases']]
    changed=[c for r in read(HERE/'CANDIDATE.json') for c in r['cases']]
    print(len(jobs),Counter(r['op'] for r in results))
    write(HERE/'BRANCHES.json',dict(before_gaps=sum(bool(c['gaps']) for c in basics),after_gaps=sum(bool(c['gaps']) for c in changed),
        shop_decisions=len(basics),rows=results,sources={p:sha(HERE/p) for p in ('session.py','candidate.py','ORIGINAL.json')}))
