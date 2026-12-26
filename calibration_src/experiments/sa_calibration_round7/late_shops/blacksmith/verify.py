from concurrent.futures import ProcessPoolExecutor
from experiments.sa_calibration_round6.reference import read,write,sha
from .. import survey
from ...wall.verify import step,legal
from . import session as mech,candidate
def branch(args):
    r,case,detail=args;s=candidate.make_session();e=s.engine;f=s.reset(r['seed'])
    for aid in r['actions'][:case['step']]:f=step(s,f,aid)
    v=e._inner._parent.state.vector;aid=detail['action'];source=e._inner._core._session
    out=dict(seed=r['seed'],step=case['step'],gold=int(v[2]),price=detail['price'],public=aid,complete=f.policy_mask is not None,offered=aid in legal(f))
    if not out['offered']:return out
    initial=mech.fx.reader().streams(source._env)[1];prior=mech.base.stock.deck(v)
    f=step(s,f,aid);w=e._inner._parent.state.vector;final=mech.fx.reader().streams(source._env)[1]
    assert mech.check_post(v,w,detail['slot'],initial,final)
    return dict(out,paid=int(v[2]-w[2]),upgraded=[(i+1,x,after) for i,(x,after) in enumerate(zip(prior,mech.base.stock.deck(w))) if x!=after],original_stream_before=initial,original_stream_after=final)
def jobs():
    rs={r['seed']:r for r in survey.all_gap_rows('discovery-late-10000-v39')}
    for r in read(survey.HERE/'HISTORICAL_106.json'):
        for c in r['shops']:
            for m in c['missing']:
                if m['item']=='WHETSTONE':yield rs[r['seed']],c,m
if __name__=='__main__':
    with ProcessPoolExecutor(2) as p:rows=list(p.map(branch,jobs()))
    write(survey.HERE/'blacksmith/BRANCHES.json',rows);print(len(rows),sum(x['offered'] for x in rows))
