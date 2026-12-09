"""Independently replay paid shop rewards and match the exact typed stock, price and RNG."""
from . import cauldron, gift_purchase, instant
from ..following_combat.capture import replay, step

def verify(row,runtime,job):
    logs=row['process_rng']
    sales=[(label,s) for label in ('cauldron_purchases','orrery_purchases') for s in logs.get(label,[])]
    if not sales:return []
    by_step={s['step']:(label,s) for label,s in sales}
    if len(by_step)!=len(sales):raise ValueError('Two receipts use the same shop payment')
    e,ss,f=replay(runtime,job,[]);matched=[]
    for j,action in enumerate(row['actions']):
        if f.engine_steps>max(by_step):break
        sale=by_step.get(f.engine_steps)
        command=e._inner._commands.get(action) if f.page=='SHOP_SCREEN' else None
        if sale is None or not isinstance(command,tuple) or command[0] not in (cauldron.OP,'verified_registered_orrery'):
            f=step(ss,f,action);continue
        label,proof=sale;is_potion=label=='cauldron_purchases'
        assert command[0]==(cauldron.OP if is_potion else 'verified_registered_orrery')
        slot=command[1];before=f.state.vector
        physical=tuple(e._source._env.observe())
        offer=cauldron.store.row_at(physical,slot)
        visible=action-110
        listing=cauldron.store.shop_rows(physical)
        assert 0<=visible<len(listing) and listing[visible][0]==slot
        item=cauldron.store.row_at(before,visible)
        assert item==listing[visible][1] and item[:5]==offer[:5] and item[5]==1
        assert (slot,item[0],item[1],item[3])==(proof['physical_slot'],2,cauldron.POT if is_potion else instant.K('ORRERY'),proof['paid'])
        words,pitch=e._courier_reward_process.state(e._source._env)
        a,b,calls=gift_purchase.presentation(words,pitch,1)
        assert list(words)==proof['before_words'] and list((a,b))==proof['after_words'] and calls==5+pitch and pitch==proof['audible']
        f=step(ss,f,action);env=e._source._env
        assert f.page=='COMBAT_REWARD' and int(before[2]-item[3])==proof['after_gold']==f.state.vector[2]
        assert instant.supplies.reader().snapshot(env)['math'][1:]==(a,b)
        if is_potion:
            ids=[int(f.state.vector[k+1]) for k in range(322,706,6) if f.state.vector[k]==3 and not f.state.vector[k+4]]
            assert ids==proof['potions']
        else:
            from . import orrery
            assert [[list(card) for card in group] for group in orrery.groups(env)]==proof['card_groups']
        matched.append(dict(kind=label,action_index=j,action=action,**proof))
    assert len(matched)==len(by_step)
    return matched
