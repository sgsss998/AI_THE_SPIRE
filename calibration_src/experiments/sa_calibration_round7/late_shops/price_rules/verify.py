from concurrent.futures import ProcessPoolExecutor
from experiments.sa_calibration_round6.reference import read,write
from experiments.ordinary_reward_hooks193.audit import RETAIL
from ...deep_state.gremlin_leader.original import execute
from .. import survey
from ...wall.verify import step,legal
from . import session as mech,candidate
def branch(job):
    row,c,d=job;s=candidate.make_session();e=s.engine;f=s.reset(row['seed'])
    for a in row['actions'][:c['step']]:f=step(s,f,a)
    v=e._inner._parent.state.vector;aid=d['action'];slot=d['slot']
    entry=dict(seed=row['seed'],step=c['step'],slot=slot,aid=aid,complete=f.policy_mask is not None,offered=aid in legal(f))
    if not entry['offered']:return entry
    f=step(s,f,aid);w=e._inner._parent.state.vector
    assert mech.settled(v,w,slot)
    raw=mech.base.stock
    prices=[[s,int(b[3]),int(n[3])] for s,(b,n) in enumerate(zip(raw.stock(v),raw.stock(w))) if b[0]]
    groups=[(s,int(r[3])) for s,r in mech.base.shop_rows(w) if r[5]]
    return dict(entry,price=d['price'],wallet=[v[2],w[2]],remaining_assets=prices,after_affordable=groups)
def jobs():
    rs={r['seed']:r for r in survey.all_gap_rows('discovery-late-10000-v39')}
    for r in read(survey.HERE/'HISTORICAL_106.json'):
        for c in r['shops']:
            for m in c['missing']:
                if m['item']=='MEMBERSHIP_CARD':yield rs[r['seed']],c,m
if __name__=='__main__':
    logs=execute(survey.HERE/'price_rules/RetailDiscount.java','RetailDiscount',('shop.ShopScreen','shop.StoreRelic','shop.StorePotion','relics.SmilingMask'))
    result=[s for s in logs.splitlines() if s.startswith('CHECK\t')];assert len(result)==16
    write(survey.HERE/'price_rules/RETAIL_DISCOUNTS.json',dict(jar=RETAIL,original='ShopScreen.applyDiscount',results=result))
    with ProcessPoolExecutor(2) as pool:receipts=list(pool.map(branch,jobs()))
    write(survey.HERE/'price_rules/BRANCHES.json',receipts);print(len(receipts),sum(r['offered'] for r in receipts))
