from concurrent.futures import ProcessPoolExecutor
from ..death_family.verify import to,step
from ..shop_range.audit import REL
from ..event_results.session import deck,relics
from ..wall.verify import legal
from experiments.sa_calibration_round6.reference import write,sha
from silent_env.runtime import StaleFrameError
from . import sources,candidate
from .session import fx


def options(f):
    return {int(f.state.vector[322+6*(a-110)]):a for a in legal(f) if 110<=a<170}

def work(job):
    path,r=job;out=[]
    def fresh():return to(candidate,r['seed'],r['actions'])
    e,s,f=fresh();opts=options(f);assert f.page=='COMBAT_REWARD' and 2 in opts
    assert f.policy_mask==f.supported_actions and not f.action_gaps
    v=f.state.vector;rid=int(v[323+6*(opts[2]-110)]);original=deck(v)
    paths=[[],[2]]
    if 5 in opts:paths.append([5])
    if 4 in opts:
        paths+=[[4],[4,2],[2,4]]
        if 5 in opts:paths+=[[4,5],[5,4]]
    paths += [[a] for a in legal(f) if 105<=a<110]
    for idx,kinds in enumerate(paths):
        if idx:e,s,f=fresh()
        actions=[];steps=[];w=f.state.vector
        for k in [*kinds,171]:
            aid=k if k in (171,105,106,107,108,109) else options(f)[k]
            prev=f;before=w;f=step(s,f,aid);w=f.state.vector
            try:s.step(aid,frame_id=prev.frame_id,action_version=prev.action_version)
            except StaleFrameError:pass
            else:raise AssertionError('Repeated a stale treasure action')
            if k in (2,5):assert not (set(options(f))&{2,5})
            elif k==4:assert w[2]==before[2]+before[323+6*(aid-110)]
            if k==2:assert relics(w)[:-1]==relics(v) and relics(w)[-1][0]==rid and w[14]==v[14]
            if k==5:assert w[14]==1 and relics(w)==relics(v)
            if k==171:assert w[6]==5
            else:assert not f.action_gaps and f.policy_mask==f.supported_actions
            changed=[(i,a,b) for i,(a,b) in enumerate(zip(deck(before),deck(w))) if a!=b]
            if changed:assert k==2 and rid==fx.PAINT and len(changed)==2
            steps.append(dict(action=aid,kind=k,hp=w[:2],gold=w[2],key=w[14],relics=relics(w),upgraded=changed,belt=w[17:22],page=f.page))
            actions.append(aid)
        if 2 not in kinds:assert deck(w)==original
        out.append(dict(sequence=kinds,actions=actions,receipts=steps))
    return dict(seed=r['seed'],old_actions=len(r['actions']),source=path.name,source_sha=sha(path),old_page='REWARD_UNVERIFIED',
                floor=v[3],initial_hp=v[:2],initial_gold=v[2],initial_belt=v[17:22],already_owned_key=v[14],relic=REL[rid],initial_actions=legal(fresh()[2]),complete=True,branches=out)

if __name__=='__main__':
    with ProcessPoolExecutor(3) as pool:rows=list(pool.map(work,sources.runs()))
    write(sources.HERE/'RESULT.json',dict(games=rows,session=sha(sources.HERE/'session.py')))
    print(len(rows),sum(len(r['branches']) for r in rows),flush=True)
