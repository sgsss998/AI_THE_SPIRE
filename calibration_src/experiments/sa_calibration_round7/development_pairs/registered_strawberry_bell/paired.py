import sys
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_following_bell import paired as previous
from . import candidate,session
from .source import HERE
run=bind(previous.run,HERE=HERE,candidate=candidate,session=session)
if __name__=='__main__':
    for b in sys.argv[1:]:run(9102,b)
