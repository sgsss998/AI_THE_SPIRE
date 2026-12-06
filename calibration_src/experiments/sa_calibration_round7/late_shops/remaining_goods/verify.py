from pathlib import Path
from experiments.sa_calibration_round6.reference import read,write
from experiments.wing_removal_640.session import observer
from .. import survey
from ...wall.verify import step,legal
from . import current,session

HERE=Path(__file__).parent
def jobs():
    data={row['seed']:row for row in survey.all_gap_rows('discovery-late-10000-v39')}
    for r in read(survey.HERE/'THROUGH_PAYMENT.json'):
        for q in r['shops']:
            for d in q['missing']:
                if d['item'] in ('BOTTLED_FLAME','POTION_BELT','OMAMORI'):
                    yield data[r['seed']],q,d

def probe(job):
    r,q,d=job;seed=r['seed']
    def state():
        e=current.make_engine();s=current.make_session(e);f=s.reset(seed)
        for a in r['actions'][:q['step']]:f=step(s,f,a)
        assert f.policy_mask is not None and d['action'] in legal(f)
        return e,s,f
    e,s,f=state();v=f.state.vector;env=e._source._env;src=e._source
    w=step(s,f,d['action'])
    assert w.state.vector[2]==v[2]-d['price']
    receipt=dict(seed=seed,step=q['step'],item=d['item'],price=d['price'],gold=v[2],remaining_gold=w.state.vector[2],complete=f.policy_mask is not None)
    if d['item']=='BOTTLED_FLAME':
        assert w.page==session.PAGE and w.policy_mask is not None and list(v[17:19])==[0,0]
        targets=list(legal(w));checked=[];allowed=session.grid(env,session.RID(d['item']))
        assert targets==list(range(110,110+len(allowed)))
        for i,a in enumerate(targets):
            if i:
                e,s,f=state();w=step(s,f,d['action']);env=e._source._env
            pos=allowed[i][0]
            assert w.state.vector[2684+i]==203+pos
            cards=observer().deck(env)
            after=step(s,w,a);assert after.page=='SHOP_SCREEN' and after.state.vector[3114:3118]==(2,pos+1,0,0)
            assert [j for j,c in enumerate(observer().deck(env)) if c[3]]==[pos]
            checked.append(dict(action=a,deck_position=pos,card=cards[pos][:3]))
        return dict(receipt,selectable=checked)
    assert w.page=='SHOP_SCREEN'
    return dict(receipt,relic=session.stock.stock.relics(w.state.vector)[-1],old_slots=int(v[16]),new_slots=int(w.state.vector[16]),belt=w.state.vector[17:22])

if __name__=='__main__':write(HERE/'BRANCHES.json',[probe(j) for j in jobs()])
