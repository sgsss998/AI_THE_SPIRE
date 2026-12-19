from concurrent.futures import ProcessPoolExecutor
from collections import Counter
from experiments.sa_calibration_round6.reference import read,write
from experiments.ordinary_reward_hooks193.audit import dump,RETAIL
from .. import survey
from ...wall.verify import step,legal
from . import candidate,session as mech
def jobs():
    games={r['seed']:r for r in survey.all_gap_rows('discovery-late-10000-v39')}
    for r in read(survey.HERE/'THROUGH_GIFTS.json'):
        for c in r['shops']:
            targets=[d for d in c['missing'] if d['kind'] in (1,3,11) or ('MAW_BANK' in c['held'] and d['kind']==2)]
            if not targets and not c['complete'] and not c['missing']:targets=[dict(action=-1,item='belt',kind=0,slot=-1,price=0)]
            for d in targets:yield games[r['seed']],c,d
def probe(arg):
    r,c,d=arg;e=candidate.make_engine();s=candidate.make_session(e);f=s.reset(r['seed'])
    for a in r['actions'][:c['step']]:f=step(s,f,a)
    v=e._inner._parent.state.vector;env=e._source._env;aid=d['action'];slot=d['slot'];held=mech.base.stock.relics(v)
    before=mech.bank(env);out=dict(seed=r['seed'],floor=c['floor'],step=c['step'],kind=d['kind'],item=d['item'],slot=slot,aid=aid,complete=f.policy_mask is not None,offered=aid in legal(f),bank_before=before,bank_held=mech.B in dict(held))
    if aid==-1:
        empty=next((105+j for j,p in enumerate(v[17:17+int(v[16])]) if p),None)
        if empty is None or empty not in legal(f):return out
        post=step(s,f,empty)
        assert post.state.vector[17+empty-105]==0 and post.state.vector[:3]==f.state.vector[:3] and mech.bank(env)==before
        return dict(out,belt_discard=empty,mask_remaining=post.policy_mask is not None)
    if not out['offered']:return out
    first=step(s,f,aid)
    if d['kind']!=11:
        w=e._inner._parent.state.vector
        if first.engine_steps==f.engine_steps:
            assert v==w and before==mech.bank(env);return dict(out,refused=True,gold=w[2])
        assert mech.goods(v,w,slot) and not mech.bank(env)
        return dict(out,old_gold=v[2],end_gold=w[2],bank_after=mech.bank(env),relic=mech.base.stock.relics(w)[-1] if d['kind']==2 else None,
             face=mech.base.stock.deck(w)[-1] if d['kind']==1 else None,belt=w[17:17+int(w[16])])
    cards=list(mech.observer().deck(env));positions=mech.eligible_purge(env,e._inner._parent.state.vector)
    assert first.page=='SHOP_GRID' and first.state.vector[2]==v[2] and mech.bank(env)==before and first.state.vector[2772]==before
    assert positions==tuple(e._source.shop_grid) and 173 in legal(first)
    back=step(s,first,173);assert back.page=='SHOP_SCREEN' and back.state.vector[2]==v[2] and mech.bank(env)==before
    review=step(s,back,aid)
    chosen=next((i for i in range(len(positions)) if cards.count(cards[positions[i]])>1),0)
    confirm=step(s,review,110+chosen);assert confirm.state.vector[2]==v[2] and mech.bank(env)==before
    reverse=step(s,confirm,173);assert reverse.page=='SHOP_GRID' and mech.bank(env)==before
    confirm=step(s,reverse,110+chosen);end=step(s,confirm,172);wanted=list(cards);removed=wanted.pop(positions[chosen])
    assert mech.observer().deck(env)==wanted and end.state.vector[2]==v[2]-d['price'] and (not out['bank_held'] or not mech.bank(env))
    return dict(out,physical_positions=positions,bottled_excluded=[i for i,card in enumerate(cards) if card[3]],removed=removed,removed_position=positions[chosen],
        picker_gold=first.state.vector[2],cancel_gold=back.state.vector[2],confirm_gold=end.state.vector[2],bank_after=mech.bank(env),grid_complete=review.policy_mask is not None)
if __name__=='__main__':
    with ProcessPoolExecutor(2) as pool:data=list(pool.map(probe,jobs()))
    original=dump(('shop.ShopScreen','relics.MawBank','cards.CardGroup','relics.CeramicFish'))
    receipts={n:{k:v for k,v in val.items() if k.startswith(('onSpendGold(','onEnterRoom(','onObtainCard(','purchasePurge(','purgeCard(','getPurgeableCards(','getGroupWithoutBottledCards('))} for n,val in original.items()}
    write(survey.HERE/'payment/BRANCHES.json',dict(jar=RETAIL,original=receipts,branches=data))
    print(len(data),Counter((x['kind'],x['offered']) for x in data),sum(x['complete'] for x in data))
