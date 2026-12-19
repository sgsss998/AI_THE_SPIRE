from concurrent.futures import ProcessPoolExecutor
from . import green_candidate,verify
from ..elite_claims import discover,extra_verify,session
from ..death_family.verify import to,step
from ..treasure_claims.verify import options
from experiments.sa_calibration_round6.reference import read,write

def run(r):
    path,record=r
    def fresh():return to(green_candidate,record['seed'],record['actions'])
    e,s,f=fresh();opts=options(f);print(record['seed'],f.page,opts,flush=True);assert set(opts)>={2,4,5,15}
    routes=[[5,2,4,171],[2,4,5,171],[4,5,15,'card',171],[171]]
    out=[]
    for path in routes:
        e,s,f=fresh();trace=[]
        for k in path:
            v=f.state.vector;assert not f.action_gaps and f.policy_mask==f.supported_actions
            a=171 if k==171 else 110 if k=='card' else options(f)[k]
            f=step(s,f,a);w=f.state.vector
            if k==5:assert w[13]==1 and session.game.relics(v)==session.game.relics(w) and 5 not in options(f)
            if k==2:assert w[13]==v[13] and session.game.relics(w)[:-1]==session.game.relics(v)
            if k==4:assert w[2]==v[2]+int(session.ECTO not in dict(session.game.relics(v)))*int(v[323+6*(a-110)])
            trace.append(dict(kind=k,action=a,gold=w[2],green_key=w[13],page=f.page,held=session.game.relics(w),belt=w[16:22]))
        assert w[6]==5;out.append(trace)
    return dict(seed=record['seed'],routes=out)
if __name__=='__main__':
    seeds={r['seed'] for r in read(extra_verify.survey.HERE/'EXTRA_RESULTS.json') if not r['resolved']}
    with ProcessPoolExecutor(2) as pool:rows=list(pool.map(run,[j for j in discover.additional() if j[1]['seed'] in seeds]))
    write(verify.HERE/'GREEN.json',rows)
