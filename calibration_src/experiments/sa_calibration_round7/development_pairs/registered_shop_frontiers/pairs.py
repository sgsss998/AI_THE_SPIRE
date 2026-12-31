"""Replay all registered physical sale positions and buy the same original occurrence."""
import gzip
import json
from concurrent.futures import ProcessPoolExecutor
from ..registered_rewards_and_guardian import edition as base
from . import candidate, source, sales_audit, prediction

edition=candidate.wrap(base)
HERE=source.HERE


def one(path):
    retail=sales_audit.compare(path)
    i=int(path.name.split('_')[1])
    case=source.files.read(HERE/f'CASE_{i:04}.json')
    engine,controller,frame=source.replay(edition,case['job'],case['prefix'])
    slot=retail['slot']
    public=next(row['public'] for row in case['after']['offers'] if row['slot']==slot)
    assert public not in case['after']['mask']
    assert frame.page=='SHOP_SCREEN' and frame.supported_actions[public],(i,slot,frame.action_gaps,engine._inner._commands)
    after=source.step(controller,frame,public)
    paid=engine._courier_reward_process.record['colorless_purchases'][-1]
    for name,other in [('bought','bought'),('paid','paid'),('replacement','replacement'),('next_price','price'),('after_gold','next_gold')]:
        assert paid[name]==retail[other],(i,slot,name)
    assert prediction.presentation(paid['before_words'],paid['audible'])[:2]==tuple(paid['after_words'])
    assert paid['physical_slot']==slot and paid['step']==frame.engine_steps and after.engine_steps==frame.engine_steps+1
    return dict(index=i,slot=slot,public=public,old=case['after']['mask'],new=[a for a,ok in enumerate(frame.supported_actions) if ok],
                gaps=list(frame.action_gaps),after_gaps=list(after.action_gaps),receipt=paid,original=retail['sha256'])


if __name__=='__main__':
    paths=sorted(HERE.glob('RETAIL_*'))
    with ProcessPoolExecutor(2) as pool:
        rows=list(pool.map(one,paths))
    assert len(rows)==17
    source.files.write(HERE/'PUBLIC_SALES.json',dict(signature=edition.interface_signature().state_sha256,rows=rows))
    print([(r['index'],r['slot'],r['gaps']) for r in rows],flush=True)
