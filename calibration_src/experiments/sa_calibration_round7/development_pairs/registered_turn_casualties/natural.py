from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_ordinary_lethal import natural as original
from ..registered_corpse_hand_selection.paired import inputs
from . import candidate,fields
import sys
source=SimpleNamespace(HERE=fields.HERE,survey=fields.survey)
geometry=original.parent.baseline.parent.geometry_for(candidate.runtime,candidate.base.geometry)
geometry.tail=candidate.base.geometry.tail
run=bind(original.parent.run,candidate=candidate,capture=source,paired=SimpleNamespace(inputs=inputs),geometry=geometry,worker=original.parent.baseline.parent.receipts.build(geometry))
def one(i):return run(i)
if __name__=='__main__':
    with ProcessPoolExecutor(2) as pool:list(pool.map(one,map(int,sys.argv[1:])))
