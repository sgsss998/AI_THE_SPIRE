"""Run both deterministic copies of each original Black Star job past the old reward boundary."""
from concurrent.futures import ProcessPoolExecutor
import gzip,json,sys
from . import candidate
from .source import HERE, files, edition
from ..registered_dagger_roster.integration import geometry_for
from ..calibrated_worker import build
candidate.runtime.parent_edition=edition
GEOMETRY=geometry_for(candidate.runtime,edition.geometry)
worker=build(GEOMETRY)

def run(i):
    src=files.read(HERE/f'INPUT_{i}.json')
    _,raw=worker(src['job'],candidate.__name__,2000)
    trace=json.loads(raw);boundary=len(src['inputs']);route=HERE/f'ROUTE_{i}.json.gz'
    assert trace['actions'][:boundary]==src['inputs'] and trace['determinism']['matched']
    route.write_bytes(gzip.compress(raw.encode(),mtime=0))
    out=dict(index=i,seed=src['job']['seed'],signature=candidate.interface_signature().state_sha256,
             old_stop=boundary,steps=len(trace['actions']),floor=trace['engine_floor'],end=trace['reason'],
             gaps=trace['cause'],incomplete=trace['incomplete_action_sets'],route=files.sha(route),
             first_partial=trace['first_partial'],first_semantic=trace['first_semantic'])
    files.write(HERE/f'NATURAL_{i}.json',out)
    print(i,boundary,out['steps'],out['floor'],out['end'],out['gaps'],out['incomplete'],flush=True)
if __name__=='__main__':
    with ProcessPoolExecutor(2) as pool:list(pool.map(run,map(int,sys.argv[1:])))
