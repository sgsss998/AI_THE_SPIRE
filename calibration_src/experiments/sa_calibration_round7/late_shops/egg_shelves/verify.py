from concurrent.futures import ProcessPoolExecutor
from collections import Counter
from experiments.sa_calibration_round6.reference import write,read
from .. import survey
from .. import session as retail
from . import candidate,session
from ...wall.verify import step,legal

def evidence(job):
    seed,prefix,aid,slot,kind=job;e=candidate.make_engine();s=candidate.make_session(e);f=s.reset(seed)
    for action in prefix:f=step(s,f,action)
    v=e._inner._parent.state.vector;types={session.EGGS[r] for r in dict(retail.stock.relics(v)) if r in session.EGGS}
    before=retail.row_at(v,slot);shop=retail.shop_rows(v)
    ordering={slot:110+j for j,(slot,_) in enumerate(shop)}
    assert ordering[slot]==aid and before[0]==kind
    view=f.state.vector[322+6*(aid-110):328+6*(aid-110)]
    if kind==1:assert tuple(view[1:3])==session.face(before,types),(view,before,types)
    out=dict(seed=seed,index=len(prefix),public=aid,slot=slot,kind=kind,price=before[3],source_face=before[1:3],
             public_face=view[1:3],types=sorted(types),available=aid in legal(f),complete=f.policy_mask is not None)
    if aid not in legal(f):return out
    after=step(s,f,aid);w=e._inner._parent.state.vector
    if kind==11:
        assert after.page=='SHOP_GRID' and after.state.vector[2]==v[2]
        if 173 not in legal(after):return dict(out,grid_complete=False)
        back=step(s,after,173)
        assert back.page=='SHOP_SCREEN' and back.state.vector[2]==v[2] and retail.stock.deck(back.state.vector)==retail.stock.deck(v)
        gr=step(s,back,aid);chosen=next(a for a in legal(gr) if 110<=a<170);confirm=step(s,gr,chosen);done=step(s,confirm,172)
        assert done.state.vector[2]==v[2]-before[3] and done.state.vector[22]==v[22]-1
        return dict(out,grid_complete=True,cancel_gold=back.state.vector[2],confirmed_gold=done.state.vector[2])
    assert session.transaction(v,w,slot,types)
    return dict(out,paid=v[2]-w[2],added=retail.stock.deck(w)[-1] if kind==1 else None,belt=w[17:17+int(w[16])])
def jobs():
    data={x['seed']:x for x in survey.all_gap_rows('discovery-mix-1000-v46')}
    for g in read(survey.HERE/'EXTENDED_BASELINE.json'):
        for c in g['cases']:
            if c['page']!='SHOP_SCREEN' or not any(r in c['held'] for r in ('MOLTEN_EGG','FROZEN_EGG','TOXIC_EGG')):continue
            for aid,slot,kind,name,price in c['missing_affordable']:
                if kind in (1,3,11):yield g['seed'],data[g['seed']]['actions'][:c['step']],aid,slot,int(kind)
if __name__=='__main__':
    with ProcessPoolExecutor(2) as p:rows=list(p.map(evidence,jobs()))
    write(survey.HERE/'egg_shelves/BRANCHES.json',rows)
    print(len(rows),Counter((r['kind'],r['available']) for r in rows),Counter(r['complete'] for r in rows))
