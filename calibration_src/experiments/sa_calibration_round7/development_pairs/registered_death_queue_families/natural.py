from concurrent.futures import ProcessPoolExecutor
from types import SimpleNamespace
import sys
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_child_split_lifecycle import natural as baseline
from ..registered_death_lifecycle import capture
from . import candidate,survey
geometry=baseline.parent.geometry_for(candidate.runtime,candidate.base.geometry)
geometry.tail=candidate.base.geometry.tail
task=SimpleNamespace(survey=survey.old,capture=capture,HERE=survey.HERE)
run_job=bind(baseline.play,candidate=candidate,source=task,geometry=geometry,worker=baseline.parent.receipts.build(geometry))
def play(i):return run_job(i)
if __name__=='__main__':
    with ProcessPoolExecutor(2) as pool:list(pool.map(play,map(int,sys.argv[1:])))
