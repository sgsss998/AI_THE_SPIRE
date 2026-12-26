"""A changed quote, process, post-purchase state or stock pool must invalidate the sale."""
from copy import deepcopy
from . import session

def check(engine,slot):
    env=engine._source._env
    v=tuple(env.observe())
    proof=session.expected(engine,v,slot)
    assert proof is not None
    snapshot=session.instant.supplies.reader().snapshot
    flags=[]
    for key,wrong in [('step',proof['step']+1),('price',proof['price']+1),('item',proof['item']+1),
                       ('words',(proof['words'][0]^1,proof['words'][1]))]:
        trial=env.clone();prior=snapshot(trial)
        try:session.consume(trial,dict(proof,**{key:wrong}))
        except ValueError:pass
        else:raise AssertionError('Accepted a stale '+key)
        assert prior==snapshot(trial) and tuple(trial.observe())==v and trial.steps==proof['step']
        flags.append('stale_'+key)
    trial=env.clone();session.consume(trial,proof);assert trial.step(81+slot)
    after=tuple(trial.observe())
    assert session.matches(trial,v,after,proof)
    for k in ('gold','hp','max_hp'):
        if session.matches(trial,v,after,dict(proof,**{k:proof[k]+1})):raise AssertionError(k)
        flags.append(k)
    for k in ('common','uncommon','rare','shop'):
        pools=deepcopy(proof['pools']);pools[k].append(-1)
        assert not session.matches(trial,v,after,dict(proof,pools=pools))
        flags.append(k+'_pool')
    shelf=list(proof['stock']);row=shelf[slot];shelf[slot]=(*row[:3],row[3]+1,row[4])
    assert not session.matches(trial,v,after,dict(proof,stock=tuple(shelf)))
    flags.append('restocked_price')
    stream=dict(proof['streams']);stream['merchant']=(0,0,0)
    assert not session.matches(trial,v,after,dict(proof,streams=stream))
    flags.append('merchant_rng')
    return flags
