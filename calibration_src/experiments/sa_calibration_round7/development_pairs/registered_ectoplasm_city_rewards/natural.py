from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_elite_generation import natural as baseline
from . import candidate
from .source import HERE

candidate.runtime.parent_edition = candidate.parent
geometry = baseline.geometry_for(candidate.runtime,candidate.parent.geometry)
run=bind(baseline.run,HERE=HERE,candidate=candidate,worker=baseline.build(geometry))
if __name__=='__main__':run(5965)
