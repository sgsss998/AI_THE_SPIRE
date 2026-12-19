from concurrent.futures import ProcessPoolExecutor
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_dagger_roster.integration import geometry_for
from ..calibrated_worker import build
from ..registered_elite_generation import natural as source
from . import candidate
from .source import HERE,CASES,elite
candidate.runtime.parent_edition=elite.edition
worker=build(geometry_for(candidate.runtime,elite.edition.geometry))
trial=bind(source.run,HERE=HERE,candidate=candidate,worker=worker)
def run(i):return trial(i)
if __name__=='__main__':
    with ProcessPoolExecutor(2) as pool:list(pool.map(run,CASES))
