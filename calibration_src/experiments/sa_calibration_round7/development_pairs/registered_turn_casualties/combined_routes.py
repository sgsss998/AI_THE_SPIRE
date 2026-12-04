from types import SimpleNamespace
from concurrent.futures import ProcessPoolExecutor
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from . import natural,composed
import sys
folder=natural.fields.HERE/'integrated';folder.mkdir(exist_ok=True)
ref=SimpleNamespace(HERE=folder,survey=natural.fields.survey)
run=bind(natural.original.parent.run,candidate=composed,capture=ref,paired=SimpleNamespace(inputs=natural.inputs),geometry=composed.geometry,
          worker=natural.original.parent.baseline.parent.receipts.build(composed.geometry))
def one(i):return run(i)
if __name__=='__main__':
    with ProcessPoolExecutor(2) as pool:list(pool.map(one,map(int,sys.argv[1:])))
