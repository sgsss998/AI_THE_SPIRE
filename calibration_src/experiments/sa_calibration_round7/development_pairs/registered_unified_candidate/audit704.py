"""Audit the signed 704 registration, deterministic repeats and continued routes."""
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..unified_physical_calibration.batch_results import fixed_results
from . import campaign, edition, fixed704

def run():
    check = bind(fixed_results, edition=edition, campaign=campaign, fixed=fixed704)
    result = check()
    print(result['signature'], result['outcomes'], result['issues'], flush=True)
    return result

if __name__ == '__main__':
    run()
