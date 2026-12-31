"""Replay both deterministic copies of every registered job from Neow to its natural next stop."""
import sys
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_elite_generation import natural as baseline
from . import candidate
from .source import HERE
from .candidate import parent as edition

candidate.runtime.parent_edition=edition
geometry=baseline.geometry_for(candidate.runtime,edition.geometry)
run=bind(baseline.run, HERE=HERE, candidate=candidate, worker=baseline.build(geometry))
if __name__=='__main__':
    for i in map(int,sys.argv[1:]):run(i)
