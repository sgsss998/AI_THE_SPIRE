from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from . import complete,natural,source,timing
from concurrent.futures import ProcessPoolExecutor
import sys
_bound=bind(natural.one,edition=complete,geometry=complete.geometry,build=timing.build)
def one(x):return _bound(x)
if __name__=='__main__':
    cases=source.listed();jobs=[cases[int(i)] for i in sys.argv[1:]] or list(cases.values())
    with ProcessPoolExecutor(max_workers=2) as p:list(p.map(one,jobs))
