from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from . import complete,gym_check,source
from .gym_complete import SilentA20
from concurrent.futures import ProcessPoolExecutor
import sys
_bound=bind(gym_check.run,edition=complete,SilentA20=SilentA20)
def run(x):return _bound(x)
if __name__=='__main__':
    ids=[int(i) for i in sys.argv[1:]] or list(source.listed())
    with ProcessPoolExecutor(max_workers=2) as p:list(p.map(run,ids))
