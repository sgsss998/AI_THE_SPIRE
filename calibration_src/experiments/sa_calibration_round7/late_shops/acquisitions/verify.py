from concurrent.futures import ProcessPoolExecutor
from experiments.sa_calibration_round6.reference import read,write
from .. import survey
from ...wall.verify import step,legal
from . import session as m,candidate
def cases():
    games={r['seed']:r for r in survey.all_gap_rows('discovery-late-10000-v39')}
    for row in read(survey.HERE/'THROUGH_PRICE.json'):
        for c in row['shops']:
            for d in c['missing']:
                if d['kind']==2 and m.K(d['item']) in m.ALL:yield games[row['seed']],c,d
def buy(job):
    r,c,d=job;s=candidate.make_session();e=s.engine;f=s.reset(r['seed'])
    for a in r['actions'][:c['step']]:f=step(s,f,a)
    v=e._inner._parent.state.vector;aid=d['action'];op=e._inner._commands.get(aid)
    result=dict(seed=r['seed'],step=c['step'],item=d['item'],price=d['price'],offered=aid in legal(f),complete=f.policy_mask is not None)
    if not result['offered']:return result
    f=step(s,f,aid);w=e._inner._parent.state.vector
    assert m.settled(v,w,d['slot'])
    shelves=list(zip(m.base.stock.stock(v),m.base.stock.stock(w)))
    return dict(result,charged=v[2]-w[2],acquired=m.base.stock.relics(w)[-1],changed_shop_cards=[i for i,(x,y) in enumerate(shelves) if x[0]==1 and x!=y])
if __name__=='__main__':
    with ProcessPoolExecutor(2) as pool:out=list(pool.map(buy,cases()))
    write(survey.HERE/'acquisitions/BRANCHES.json',out);print(len(out),sum(x['offered'] for x in out))
