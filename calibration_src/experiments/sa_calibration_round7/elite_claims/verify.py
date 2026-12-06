from concurrent.futures import ProcessPoolExecutor
from ..death_family.verify import to,step
from ..wall.verify import legal
from ..event_results.session import deck,relics
from ..treasure_claims.verify import options
from experiments.sa_calibration_round6.reference import write,sha,read
from silent_env.runtime import StaleFrameError
from . import candidate,survey,session

def run(job):
    folder,r=job
    def fresh():return to(candidate,r['seed'],r['actions'])
    e,s,f=fresh()
    if not isinstance(e._inner.delegate._reward,session.Elite):return None
    v=f.state.vector;opts=options(f);assert f.page=='COMBAT_REWARD' and 2 in opts
    assert not f.action_gaps and f.policy_mask==f.supported_actions
    actions=[[171],[2,171],[4,171],[15,177,2,15,177,171]]
    groups=[row for row in e._inner.delegate._reward.rows if row[0]==1]
    actions.extend([seq for i in range(len(groups)) for seq in ([15,'c'+str(i),2,171],[2,15,'c'+str(i),171])])
    if 3 in opts:actions += [[3,171],[2,3,4,171]]
    results=[]
    for j,seq in enumerate(actions):
        if j:e,s,f=fresh()
        trace=[]
        for kind in seq:
            w=f.state.vector;old=f
            if isinstance(kind,str):a=110+int(kind[1:])
            elif kind in (171,177):a=kind
            else:a=options(f)[kind]
            row=w[322+6*(a-110):328+6*(a-110)] if 110<=a<170 else None
            f=step(s,f,a);v2=f.state.vector
            try:s.step(a,frame_id=old.frame_id,action_version=old.action_version)
            except StaleFrameError:pass
            else:raise AssertionError('Repeated elite reward action')
            if isinstance(kind,str):assert deck(v2)==deck(w)+((int(row[1]),int(row[2])),)
            if kind==2:assert relics(v2)==relics(w)+((int(row[1]),session.COUNTERS[int(row[1])]),)
            if kind==171:assert v2[6]==5
            else:assert not f.action_gaps and f.policy_mask==f.supported_actions
            trace.append(dict(kind=kind,action=a,source=row,new_page=f.page,hp=v2[:2],gold=v2[2],belt=v2[17:22],last_card=deck(v2)[-1],relics=relics(v2)))
        results.append(trace)
    return dict(seed=r['seed'],prefix=len(r['actions']),source=folder,drop=next(survey.REL[int(x[1])] for x in [v[322+i:328+i] for i in range(0,384,6)] if x[0]==2),routes=results)

if __name__=='__main__':
    orig={x['seed'] for x in read(survey.HERE/'SURVEY.json')}
    with ProcessPoolExecutor(3) as pool:rows=[r for r in pool.map(run,[x for x in survey.records() if x[1]['seed'] in orig]) if r]
    write(survey.HERE/'RESULT.json',dict(games=rows,source=sha(survey.HERE/'session.py')))
    print(len(rows),sum(len(x['routes']) for x in rows))
