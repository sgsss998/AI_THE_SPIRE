from concurrent.futures import ProcessPoolExecutor
from experiments.sa_calibration_round6.reference import write,read
from .. import survey
from .. import session as ordinary
from . import candidate,session
from ...wall.verify import step,legal
from silent_env.runtime import StaleFrameError

def branch(args):
    seed,prefix,aid,info=args;e=candidate.make_engine();s=candidate.make_session(e);f=s.reset(seed)
    for a in prefix:f=step(s,f,a)
    v=e._inner._parent.state.vector;op=e._inner._commands.get(aid);slot=info[1]
    name=info[3]
    item=dict(seed=seed,step=len(prefix),action=aid,slot=slot,item=name,price=info[4],complete=f.policy_mask is not None)
    if aid not in legal(f):return dict(item,settled=False,reason='unavailable',op=op)
    selected=ordinary.row_at(v,slot)
    assert selected[1]==ordinary.stock.relic_id(name)
    after=step(s,f,aid);w=e._inner._parent.state.vector
    assert session.settled(v,w,slot)
    try:s.step(aid,frame_id=f.frame_id,action_version=f.action_version)
    except StaleFrameError:pass
    else:raise AssertionError('Expired quote was reused')
    return dict(item,settled=True,op=op,gold=[v[2],w[2]],health=[v[:2],w[:2]],end_relic=ordinary.stock.relics(w)[-1])
def jobs(label,file):
    data={x['seed']:x for x in survey.all_gap_rows(label)}
    for game in read(survey.HERE/file):
        for case in game['cases']:
            for item in case['missing_affordable']:
                if item[2]==2 and ordinary.stock.relic_id(item[3]) in session.FACES:
                    yield game['seed'],data[game['seed']]['actions'][:case['step']],item[0],item
if __name__=='__main__':
    args=[*jobs('discovery-mix-1000-v46','EXTENDED_BASELINE.json'),*jobs('discovery-300-v46','BASELINE.json')]
    with ProcessPoolExecutor(2) as pool:rows=list(pool.map(branch,args))
    write(survey.HERE/'special_values/BRANCHES.json',rows)
    print(len(rows),sum(x['settled'] for x in rows),sum(x['complete'] for x in rows))
