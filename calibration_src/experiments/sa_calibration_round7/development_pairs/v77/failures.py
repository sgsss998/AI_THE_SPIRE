"""Preserve the first failing public claim and both physical reward states in the current candidate."""
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import json
from ... import complete_shop_return_and_city as edition,campaign
from . import campaign as runner
from ..following_combat.capture import replay,step
from ...shop_range.audit import REL,POT
from ...event_results.session import deck,relics
from ...wall.verify import legal
HERE=Path(__file__).resolve().parent/'physical_failures'
PRIOR=HERE.parents[1]/'process-recheck-v57-10000-v76'
def capture(core):
    b=core.raw_base
    return dict(resources=list(b[:6]),floor=b[3],area=b[5:10],deck=deck(b),
                relics=[(REL.get(k),count) for k,count in relics(b)],belt=[POT.get(w) for w in b[17:17+int(b[16])]],
                keys=b[12:15],rows=[list(b[k:k+6]) for k in range(322,706,6) if b[k]],
                physical_step=core.engine_steps,packet=core.packet_sha256)
def one(i):
    page=campaign.read(PRIOR/f'{i}.json');job=page['job']
    _,encoded=runner.worker(job,edition.__name__,2000)
    row=json.loads(encoded)
    out=dict(index=i,job=job,signature=edition.interface_signature().state_sha256,
             previous=page['after']['cause'],reason=row['reason'],trace=row['trace_sha256'],repeat=row['determinism'])
    if row['reason']=='step_error':
        e,s,f=replay(edition,job,row['actions'])
        owner=e._inner.delegate._reward; a=row['stop']['action'];assert a in legal(f)
        backend=owner.provider.backend if owner else e._source
        out.update(operation=getattr(owner,'choices',{}).get(a),owner=type(owner).__name__,choice=a,actions=row['actions'],before=capture(backend._current),
                   public_rows=[list(f.state.vector[k:k+6]) for k in range(322,706,6) if f.state.vector[k]],public=legal(f))
        try:step(s,f,a)
        except Exception as err:out['error']=f'{type(err).__name__}: {err}'
        else:raise AssertionError('Previously published failing action now succeeds on independent replay')
        out['after']=capture(backend._current);assert any(out['error'] in c for c in row['cause'])
    campaign.write(HERE/f'{i}.json',out)
    print(i,out['reason'],out.get('operation'),out.get('error'),out.get('before',{}).get('relics'),out.get('after',{}).get('relics'),flush=True)
if __name__=='__main__':
    import sys
    HERE.mkdir(exist_ok=True)
    with ProcessPoolExecutor(2) as pool:list(pool.map(one,[int(x) for x in sys.argv[1:]]))
