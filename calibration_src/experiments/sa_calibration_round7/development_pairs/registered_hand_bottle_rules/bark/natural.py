from concurrent.futures import ProcessPoolExecutor
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..deferred import natural
from .. import source
from . import edition,geometry,receipts
one=bind(natural.one,edition=edition,geometry=geometry,build=receipts.build)
def registered(c):return one(c)
if __name__=='__main__':
    import sys
    cases=source.cases()
    selected=[cases[int(i)] for i in sys.argv[1:]] if sys.argv[1:] else list(cases.values())
    with ProcessPoolExecutor(max_workers=2) as worker:list(worker.map(registered,selected))
