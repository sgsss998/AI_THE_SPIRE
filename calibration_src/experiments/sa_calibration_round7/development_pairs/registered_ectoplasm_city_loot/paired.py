from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_repeat_black_star import paired as base
from . import candidate
from .source import HERE

run=bind(base.run,HERE=HERE,candidate=candidate)
if __name__=='__main__':
    import sys
    for branch in sys.argv[1:]:run(5965,branch)
