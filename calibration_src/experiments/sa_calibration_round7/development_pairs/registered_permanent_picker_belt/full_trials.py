from concurrent.futures import ProcessPoolExecutor
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_selection_controls import natural,timing
from . import trials,source,complete,receipts
import sys
bound=bind(natural.one,edition=complete,geometry=complete.geometry,source=trials.src,build=receipts.build)
def one(c):return bound(dict(c,source_route=c['route']))
if __name__=='__main__':
    ids=set(map(int,sys.argv[1:]));jobs=[c for c in source.cases() if not ids or c['index'] in ids]
    with ProcessPoolExecutor(max_workers=2) as p:list(p.map(one,jobs))
