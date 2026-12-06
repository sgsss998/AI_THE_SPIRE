from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_dagger_roster.integration import geometry_for
from ..calibrated_worker import build
from ..registered_elite_generation import natural as base
from . import candidate
from .source import HERE,CASES
candidate.runtime.parent_edition=candidate.parent
worker=build(geometry_for(candidate.runtime,candidate.parent.geometry));trial=bind(base.run,HERE=HERE,candidate=candidate,worker=worker)
if __name__=='__main__':
    for i in CASES:trial(i)
