"""Read the actual stock and physical effect of a paid relic before enabling its action."""
import json
import numpy as np
from pathlib import Path
from ..registered_shop_frontiers import source
from ...late_shops.courier.supplies import session as supplies
from ...late_shops.typed_gifts import session as typed
from ...shop_range.followup import effects
from ...late_shops.payment import session as payment
from ...shop_orrery.kernel import reader
from .original import HERE

INDICES=(2299,4101,4398,4522,4925,5265,5748,7039,7970,8735,9929)

def read(env, backend):
    v=tuple(env.observe())
    names=source.store
    return dict(base=v[:32],deck=[(backend.CARD_IDS[int(x)-1],up) for x,up in supplies.store.stock.deck(v)],
                held=[(backend.RELIC_NAMES[int(x)-1],val) for x,val in supplies.store.stock.relics(v)],
                stock=supplies.store.stock.stock(v) if v[6]==8 else [],
                choices=[v[i:i+6] for i in range(322,706,6) if v[i]],bank=payment.bank(env),
                rng=supplies.reader().snapshot(env),card_rng=reader().random_state(env))

def one(i):
    c=source.files.read(source.HERE/f'CASE_{i:04}.json')
    e,ss,f=source.replay(source.edition,c['job'],c['prefix'])
    env=e._source._env
    slot=c['missing_physical_offers'][0]['slot']
    assert len(c['missing_physical_offers'])==1 and env.is_valid(81+slot)
    trial=env.clone()
    before=read(env,e._source._backend)
    assert trial.step(81+slot)
    after=read(trial,e._source._backend)
    src=effects.reader().streams(env)[0] if c['missing_physical_offers'][0]['name']=='CAULDRON' else None
    typed_proof=None
    try:typed_proof=typed.receipt(trial,tuple(env.observe()),slot,src) if c['missing_physical_offers'][0]['name'] in ('CAULDRON','ORRERY') else None
    except (ValueError,IndexError,RuntimeError) as error:typed_proof={'exception':str(error)}
    data=dict(index=i,seed=c['job']['seed'],slot=slot,item=c['missing_physical_offers'][0]['name'],
                      source_case=source.files.sha(source.HERE/f'CASE_{i:04}.json'),before=before,after=after,typed=typed_proof)
    def scalar(value):
        if isinstance(value,np.generic):return value.item()
        raise TypeError(type(value).__name__)
    source.files.write(HERE/f'PHYSICAL_{i:04}.json',json.loads(json.dumps(data,default=scalar)))
    print(i,c['missing_physical_offers'][0]['name'],after['base'][6],len(after['choices']),bool(typed_proof),flush=True)

if __name__=='__main__':
    for i in INDICES:one(i)
