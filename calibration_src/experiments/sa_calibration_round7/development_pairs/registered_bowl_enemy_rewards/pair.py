import sys
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_adventurer_rewards import pair as previous
from . import candidate
from .source import HERE,CASES
run=bind(previous.run,HERE=HERE,candidate=candidate)
if __name__=='__main__':
    for i in CASES:run(i,sys.argv[1])
