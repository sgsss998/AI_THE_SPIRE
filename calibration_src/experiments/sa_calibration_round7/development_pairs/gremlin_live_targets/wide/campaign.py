"""Route full original transcript jobs through the same versioned 3446 comparator as interactive checks."""
from pathlib import Path
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ....deep_state.historical_routes.current.build_paths.panache.wide import campaign as parent
from . import compare,edition
DEFAULT=edition.__name__
P=Path(__file__).resolve().parent
audited_worker=bind(parent.audited_worker,compare=compare)
worker=bind(parent.worker,audited_worker=audited_worker)
receipt=parent.receipt
process=parent.process

def environment(name):
    report=parent.environment(name)
    for path in [*P.glob('*.py'),P.parent/'session.py',P.parent/'candidate.py',P.parent/'coordinates.py']:
        report['runner_sources'][str(path.relative_to(parent.files.HERE))]=parent.files.sha(path)
    return report
def main():
    return bind(parent.batch.main,DEFAULT=DEFAULT,environment=environment,runner=SimpleNamespace(worker=worker))()
if __name__=='__main__':main()
