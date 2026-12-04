"""Match a recorded ordinary relic purchase to the same replayed stock and payment."""
from . import instant
from ..following_combat.capture import replay, step

def verify(row,runtime,job):
    sales=row['process_rng'].get('instant_relic_purchases',[])
    if not sales:
        return []
    by_step={r['step']:r for r in sales}
    assert list(by_step)==sorted(by_step) and len(sales)==len(by_step)
    engine,session,frame=replay(runtime,job,[])
    seen=[]
    for index,action in enumerate(row['actions']):
        if frame.engine_steps>max(by_step):
            break
        sale=by_step.get(frame.engine_steps)
        binding=engine._inner._commands.get(action) if frame.page=='SHOP_SCREEN' else None
        if sale is None or not isinstance(binding,tuple) or binding[0]!=instant.OP:
            frame=step(session,frame,action)
            continue
        slot=binding[1]
        item=instant.store.row_at(frame.state.vector,slot)
        assert frame.supported_actions[action] and (slot,item[1],item[3])==(sale['physical_slot'],sale['item'],sale['paid'])
        words,pitch=engine._courier_reward_process.state(engine._source._env)
        assert list(words)==sale['before_words'] and pitch==sale['audible']
        assert list(instant.presentation(words,pitch)[:2])==sale['after_words']
        gold=frame.state.vector[2]
        frame=step(session,frame,action)
        assert int(frame.state.vector[2])==gold-sale['paid']==sale['after_gold']
        assert engine._courier_reward_process.record['instant_relic_purchases'][-1]==sale
        seen.append(dict(kind='regular_shop_relic',action_index=index,action=action,**sale))
    assert len(seen)==len(sales)
    return seen
