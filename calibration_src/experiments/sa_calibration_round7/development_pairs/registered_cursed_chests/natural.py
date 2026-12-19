"""Replay the old seven jobs with their original policy and randomness all the way to the next endpoint."""
import gzip,json
from concurrent.futures import ProcessPoolExecutor
from types import SimpleNamespace
from . import candidate
from .capture import HERE,CASES,files
from ..registered_dagger_roster.integration import geometry_for
from ..registered_family_candidate import geometry as inherited
from ..calibrated_worker import build
candidate.runtime.parent_edition=candidate.parent
geometry=geometry_for(candidate.runtime,inherited)
worker=build(geometry)

def trial(i):
    d=files.read(HERE/f'INPUT_{i}.json')
    _,blob=worker(d['job'],candidate.__name__,2000)
    out=json.loads(blob);prefix=d['inputs'];actions=out['actions']
    assert out['determinism']['matched'] and actions[:len(prefix)]==prefix
    dest=HERE/f'ROUTE_{i}.json.gz';dest.write_bytes(gzip.compress(blob.encode(),mtime=0))
    result=dict(index=i,seed=d['seed'],signature=candidate.interface_signature().state_sha256,old_stop=len(prefix),
                steps=len(actions),passed_chest=len(actions)>len(prefix),end=out['reason'],floor=out['engine_floor'],
                gaps=out['cause'],incomplete=out['incomplete_action_sets'],route_sha256=files.sha(dest))
    files.write(HERE/f'NATURAL_{i}.json',result)
    print(result,flush=True)
    return result

if __name__=='__main__':
    with ProcessPoolExecutor(2) as pool:list(pool.map(trial,CASES))
