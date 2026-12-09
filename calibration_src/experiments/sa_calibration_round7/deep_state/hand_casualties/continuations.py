"""Replay the fixed benchmark policy and both v57 discovery witnesses on the current public geometry."""
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from ... import campaign as files, regression as fixtures
from ...seven_runner import campaign,geometry,regression
from . import candidate
from .survey import HERE

def fixed():
    old=next(r for r in fixtures.read(fixtures.PARENT/'regression/RESULT.json')['records'] if r['seed']==8000024)
    out=regression.replay((candidate.__name__,candidate.interface_signature().observation_dimension,old))
    assert out['reason'] in ('loss','act3_win','heart_win') and out['engine_floor']==out['summary_floor']
    files.write(HERE/'FIXED.json',out)
    return dict(seed=out['seed'],reason=out['reason'],actions=len(out['actions']),floor=out['engine_floor'],
                exact_prefix=out['actions'][:252]==files.read(HERE/'BASELINE.json')[0]['actions'])

def trial(seed):
    with geometry.using(candidate.interface_signature()):
        q=campaign.trial(seed,'fixed',cap=2000,runtime=candidate,verify_repeat=True)
    files.write(HERE/f'DISCOVERY_{seed}.json',q)
    return dict(seed=seed,reason=q['reason'],actions=len(q['actions']),floor=q['engine_floor'],repeat=q['determinism']['matched'])

if __name__=='__main__':
    f=fixed();print(f,flush=True)
    with ProcessPoolExecutor(2) as workers:res=list(workers.map(trial,(6865764266203531324,1964709210374542430)))
    files.write(HERE/'CONTINUATIONS.json',[f,*res]);print(res,flush=True)
