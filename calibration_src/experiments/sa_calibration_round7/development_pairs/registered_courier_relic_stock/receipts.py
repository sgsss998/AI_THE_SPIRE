"""Replay each logged sale and independently compare the till, data streams, pools and paid item."""
from ..following_combat.capture import replay,step
from . import rules,session

def verify(row,runtime,job):
    sales=row['process_rng'].get('courier_relic_sales',[])
    if not sales:return []
    pending={r['step']:r for r in sales}
    if len(pending)!=len(sales):raise ValueError('Two Courier sales at one payment')
    e,controller,f=replay(runtime,job,[])
    found=[]
    for j,action in enumerate(row['actions']):
        if not pending:break
        at=f.engine_steps
        command=e._inner._commands.get(action) if f.page=='SHOP_SCREEN' else None
        sale=pending.get(at)
        if sale is None or not isinstance(command,tuple) or command[0]!=session.OP:
            f=step(controller,f,action);continue
        env=e._source._env
        before=tuple(env.observe())
        slot=command[1]
        entry=session.store.row_at(before,slot)
        assert (entry[0],entry[1],slot,entry[3])==(2,sale['item'],sale['slot'],sale['paid'])
        physical=session.positions.observer().snapshot(env)
        streams=session.instant.supplies.reader().snapshot(env)
        owned=session.store.stock.relics(before)
        expected=rules.draw(physical,physical['merchant'],session.MEMBER in dict(owned),session.EXCLUDED)
        assert (expected['name'],expected['price'])==(sale['replacement'],sale['next_price'])
        words,sound=e._courier_reward_process.state(env)
        a,b,n=rules.presentation(words,sound,entry[1]==session.PEAR)
        assert list(words)==sale['before_words'] and [a,b]==sale['after_words'] and (sound,n)==(sale['audible'],sale['draws'])
        f=step(controller,f,action)
        after=tuple(env.observe());next_shelf=session.positions.observer().snapshot(env)
        assert after[2]==before[2]-entry[3]==sale['gold']
        gain=10 if entry[1]==session.PEAR else 0
        assert after[:2]==(before[0]+gain,before[1]+gain)
        assert session.store.stock.deck(before)==session.store.stock.deck(after)
        assert session.store.stock.relics(after)==owned+((sale['item'],int(sale['item']==session.NIB)),)
        assert tuple(map(int,next_shelf['merchant']))==expected['merchant']
        assert all(next_shelf[k]==expected['pools'][k] for k in rules.KEPT)
        assert session.store.row_at(after,slot)[:5]==(2,sale['replacement'],0,sale['next_price'],entry[4])
        assert session.instant.supplies.reader().snapshot(env)['math']==(streams['math'][0]+n,a,b)
        found.append(dict(kind='courier_relic_sale',action_index=j,action=action,**pending.pop(at)))
    if pending:raise ValueError('A registered Courier sale was not reached on independent replay')
    return found
