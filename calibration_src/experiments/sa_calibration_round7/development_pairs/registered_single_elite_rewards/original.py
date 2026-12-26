from pathlib import Path
import sys
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_elite_generation import original as base
HERE=Path(__file__).resolve().parent
run=bind(base.run,HERE=HERE)
if __name__=='__main__':
    for i in map(int,sys.argv[2:]):run(i,sys.argv[1])
