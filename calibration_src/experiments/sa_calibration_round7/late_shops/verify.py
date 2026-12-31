from pathlib import Path
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from experiments.sa_calibration_round6.reference import write
from ..shop_range import audit
from ..wall.verify import legal,step
from silent_env.runtime import StaleFrameError
from . import survey,candidate,session

def sample(args):
    row,index,items,test_aid=args
    e=candidate.make_engine();s=candidate.make_session(e);f=s.reset(row['seed'])
    for a in row['actions'][:index]:f=step(s,f,a)
    assert f.page=='SHOP_SCREEN'
    before=e._inner._parent.state.vector;original={int(a):[int(slot),name,int(price)] for a,slot,_,name,price in items}
    op=[(a,v[1]) for a,v in e._inner._commands.items() if isinstance(v,tuple) and v[0]==session.OP]
    if not any(a==test_aid for a,_ in op):return dict(seed=row['seed'],step=index,missing=original,added=op,complete=f.policy_mask is not None,reason='case retained')
    aid,slot=next(x for x in op if x[0]==test_aid);item=original[aid];assert slot==item[0] and aid in legal(f)
    held=session.stock.relics(before);face=int(session.row_at(before,slot)[1]);after=step(s,f,aid)
    end=e._inner._parent.state.vector;assert session.settlement(before,end,slot) and after.page=='SHOP_SCREEN'
    try:s.step(aid,frame_id=f.frame_id,action_version=f.action_version)
    except StaleFrameError:pass
    else:raise AssertionError('Quote could be reused')
    return dict(seed=row['seed'],step=index,action=aid,slot=slot,item=item[1],price=item[2],gold=[before[2],end[2]],
        public_complete=f.policy_mask is not None,other_offers=sorted(set(legal(f))-{aid}),bag=list(map(int,before[17:17+int(before[16])])),
        acquired=session.stock.relics(end)[-1],after_gold_and_stock_verified=True,receipt_reuse_rejected=True)

def cases(label):
    rows={r['seed']:r for r in survey.all_gap_rows(label)}
    import json
    base='BASELINE' if label=='discovery-300-v46' else 'EXTENDED_BASELINE'
    for saved in json.loads((survey.HERE/(base+'.json')).read_text()):
        row=rows[saved['seed']]
        for c in saved['cases']:
            if c['gaps']:
                for aid,slot,kind,name,price in c['missing_affordable']:
                    if kind==2 and name in session.RULES['eligible']:yield row,c['step'],c['missing_affordable'],aid
if __name__=='__main__':
    import sys
    label=sys.argv[1] if len(sys.argv)>1 else 'discovery-300-v46'
    with ProcessPoolExecutor(2) as pool:out=list(pool.map(sample,cases(label)))
    write(survey.HERE/('PURCHASES_'+label+'.json'),out)
    print([(r['seed'],r.get('item'),r.get('public_complete'),r.get('reason')) for r in out])
