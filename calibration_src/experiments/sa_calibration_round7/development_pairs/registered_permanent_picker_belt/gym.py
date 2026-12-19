from concurrent.futures import ProcessPoolExecutor
from types import SimpleNamespace
import sys
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_selection_controls import gym_check
from . import edition,source
check=bind(gym_check.run,edition=edition,SilentA20=edition.SilentA20,source=SimpleNamespace(HERE=source.HERE,files=source.files,hand=source.old.hand))
def one(i):return check(i)
if __name__=='__main__':
    ids=[int(x) for x in sys.argv[1:]] or [c['index'] for c in source.cases()]
    with ProcessPoolExecutor(max_workers=2) as p:list(p.map(one,ids))
