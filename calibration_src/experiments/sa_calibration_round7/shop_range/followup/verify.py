"""Dispatch the added controls, comparing the quoted item and every affected physical slot."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from experiments.sa_calibration_round6.reference import read,write,sha
from experiments.sa_calibration_round7.death_family.verify import step,to
from experiments.sa_calibration_round7.wall.verify import legal
from silent_env.runtime import StaleFrameError
from . import candidate,development,effects
from .. import audit,session as base

HERE=development.HERE
def jobs():
    old=[('300',read(HERE.parent/'CANDIDATE.json'),read(HERE.parent/'FOLLOWUP.json'),audit.inputs())]
    old.append(('new',read(HERE/'NEW_ROUTES.json')['games'],read(HERE/'CROSSCHECK.json')['games'],development.select()[1]))
    for cohort,pre,post,runs in old:
        doc={r['seed']:r for r in runs}
        for x,y in zip(pre,post,strict=True):
            assert x['seed']==y['seed']
            assert len(x['cases'])==len(y['cases'])
            for a,b in zip(x['cases'],y['cases'],strict=True):
                assert (a['page'],a['step'],a['action'])==(b['page'],b['step'],b['action']) and set(a['legal'])<=set(b['legal'])
                for q in sorted(set(b['legal'])-set(a['legal'])):
                    yield cohort,x['seed'],doc[x['seed']]['actions'][:b['step']],q

def one(job):
    cohort,seed,history,aid=job;e,s,f=to(candidate,seed,history);v=f.state.vector
    typ,slot=e._inner._commands[aid]; page=f.page; init=effects.reader().streams(e._source._env)
    wframe=step(s,f,aid);w=wframe.state.vector; final=effects.reader().streams(e._source._env)
    details={}
    if typ=='r7_extra_stock':
        rid=int(base.row_at(v,aid-110)[1]);details={'relic':audit.REL[rid],'price':v[322+(aid-110)*6+3],'paid':v[2]-w[2]}
        assert details['price']==details['paid'] and base.relics(w)[-1]==(rid,0)
        if rid==effects.PRISM:
            assert w[1699]==w[1772]==1
            door=step(s,wframe,178);mapf=step(s,door,171)
            assert mapf.state.vector[1699]==mapf.state.vector[1772]==1
            from experiments.sa_calibration_round7.episode import select
            from collections import Counter
            import random
            rng=random.Random(seed);visits=Counter();cur=mapf
            for i in range(400):
                if cur.state.vector[7] or cur.done:break
                opts=legal(cur)
                if not opts:break
                cur=step(s,cur,select(cur,opts,rng,'survival',visits))
            details.update(next_fight=bool(cur.state.vector[7]),battle_orbs=cur.state.vector[1699],battle_actions=legal(cur))
            assert cur.state.vector[7] and cur.state.vector[1699]==1
        if rid==effects.PAINT:
            details['positions']=[i+1 for i,(x,y) in enumerate(zip(base.deck(v),base.deck(w))) if x!=y]
            assert len(details['positions'])==2
    elif typ=='r7_brew':
        details={'native_stream_before':init[0],'native_stream_after':final[0],'belt_before':v[17:22],'belt_after':w[17:22]}
        assert effects.check_brew(v,w,slot,init[0],final[0])
    elif typ=='r7_grid_drop':
        assert w[17+slot]==0 and v[17+slot] and page==wframe.page and v[:17]==w[:17]
        if wframe.page=='SHOP_GRID_CONFIRM':wframe=step(s,wframe,173)
        backed=step(s,wframe,173);assert backed.page=='SHOP_SCREEN' and backed.state.vector[2]==v[2] and backed.state.vector[17+slot]==0
        details={'kept_gold':backed.state.vector[2],'retained_empty_slot':slot}
    elif typ=='r7_cancel_offer':
        if page=='SHOP_GRID_CONFIRM':
            assert wframe.page=='SHOP_GRID' and base.deck(w)==base.deck(v);wframe=step(s,wframe,173)
        assert wframe.page=='SHOP_SCREEN' and wframe.state.vector[2]==v[2] and base.deck(v)==base.deck(wframe.state.vector)
        again=step(s,wframe,110);assert again.page=='SHOP_GRID' and again.state.vector[2]==v[2]
        after=step(s,step(s,again,110),172);assert after.page=='SHOP_SCREEN' and after.state.vector[22]==v[22]-1
        details={'kept_gold':wframe.state.vector[2],'paid_once_on_second_attempt':v[2]-after.state.vector[2]}
    else:raise ValueError(typ)
    try:s.step(aid,frame_id=f.frame_id,action_version=f.action_version)
    except StaleFrameError:pass
    else:raise AssertionError('Receipt reused')
    return dict(cohort=cohort,seed=seed,step=len(history),page=page,action=aid,op=typ,details=details)
if __name__=='__main__':
    items=list(jobs())
    with ProcessPoolExecutor(max_workers=2) as pool:results=list(pool.map(one,items))
    print(len(items),Counter(r['op'] for r in results))
    write(HERE/'TRANSACTIONS.json',dict(rows=results,sources={p:sha(HERE/p) for p in ('effects.py','native.py','ORIGINAL.json','session.py','physical.cpp')}))
