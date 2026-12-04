"""Bind recorded Courier purchases to their original physical shelf and the actual replayed action."""
from . import prediction
from . import session as colorless
from ..following_combat.capture import replay,step


def verify(row, runtime, job):
    receipts=row['process_rng'].get('colorless_purchases',[])
    if not receipts:
        return []
    by_step={r['step']:r for r in receipts}
    assert len(by_step)==len(receipts) and list(by_step)==sorted(by_step)
    engine,controller,frame=replay(runtime,job,[])
    checked=[]
    for i,action in enumerate(row['actions']):
        if frame.engine_steps>max(by_step):
            break
        expected=by_step.get(frame.engine_steps)
        if expected is None or frame.page!='SHOP_SCREEN':
            frame=step(controller,frame,action)
            continue
        binding=engine._inner._commands.get(action)
        if not isinstance(binding,tuple) or binding[0]!=colorless.OP:
            frame=step(controller,frame,action)
            continue
        assert expected['physical_slot']==binding[1] and frame.supported_actions[action]
        assert list(engine._courier_reward_process.state(engine._source._env)[0])==expected['before_words']
        a,b,_=prediction.presentation(expected['before_words'],expected['audible'])
        assert [a,b]==expected['after_words']
        frame=step(controller,frame,action)
        assert expected==engine._courier_reward_process.record['colorless_purchases'][-1]
        assert int(frame.state.vector[2])==expected['after_gold']
        checked.append(dict(action_index=i,action=action,**expected))
    assert len(checked)==len(receipts)
    return checked
