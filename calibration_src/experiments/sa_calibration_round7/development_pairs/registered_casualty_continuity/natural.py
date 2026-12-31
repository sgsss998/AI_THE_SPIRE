from types import SimpleNamespace
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_turn_casualties import natural as base
from . import candidate
import sys
HERE=Path(__file__).resolve().parent
ref=SimpleNamespace(HERE=HERE,survey=base.fields.survey)
run=bind(base.original.parent.run,candidate=candidate,capture=ref,paired=SimpleNamespace(inputs=base.inputs),geometry=candidate.geometry,
          worker=base.original.parent.baseline.parent.receipts.build(candidate.geometry))
def one(i):return run(i)
if __name__=='__main__':
    with ProcessPoolExecutor(2) as pool:list(pool.map(one,map(int,sys.argv[1:])))
