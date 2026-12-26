from concurrent.futures import ProcessPoolExecutor
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_corpse_hand_selection import natural as parent
from . import capture,candidate,paired
import sys
geometry=parent.baseline.parent.geometry_for(candidate.runtime,candidate.base.geometry)
geometry.tail=candidate.base.geometry.tail
run=bind(parent.run,candidate=candidate,capture=capture,paired=paired,geometry=geometry,worker=parent.baseline.parent.receipts.build(geometry))
def play(i):return run(i)
if __name__=='__main__':
    with ProcessPoolExecutor(2) as pool:list(pool.map(play,map(int,sys.argv[1:])))
