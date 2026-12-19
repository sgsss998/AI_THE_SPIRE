from concurrent.futures import ProcessPoolExecutor
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..deferred import natural
from .. import source
from . import edition,geometry
one=bind(natural.one,edition=edition,geometry=geometry)
def registered(c):return one(c)
if __name__=='__main__':
    cases=list(source.cases().values())
    with ProcessPoolExecutor(max_workers=2) as worker:list(worker.map(registered,cases))
