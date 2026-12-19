import sys
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_elite_generation import natural,pair
from ..registered_dagger_roster.integration import geometry_for
from ..calibrated_worker import build
from .original import HERE
from . import candidate
candidate.runtime.parent_edition=candidate.parent
worker=build(geometry_for(candidate.runtime,candidate.parent.geometry))
trial=bind(natural.run,HERE=HERE,candidate=candidate,worker=worker)
compare=bind(pair.run,HERE=HERE,candidate=candidate)
if __name__=='__main__':
    for i in (2571,5522):
        if sys.argv[1]=='natural':trial(i)
        else:compare(i,'claims')
