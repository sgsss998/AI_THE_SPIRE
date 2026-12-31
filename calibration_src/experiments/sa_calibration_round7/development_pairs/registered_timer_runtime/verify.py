"""Check full process receipts and outcomes against the exact registered cohorts."""
import sys
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_exploder_timer import edition
from ..registered_bell_hand_and_rewards import cohorts
from ..unified_physical_calibration import batch_results
from . import campaign, fixed

def development():
    report = bind(batch_results.development, edition=edition, campaign=campaign,
                  cohorts=cohorts, DEV_NAME='development-exploder-public-200')()
    assert report['repeated'] == 200 and report['actions'] == 32670
    assert report['results']['outcomes'] == {'loss': 200} and not report['issues']
    return report

def regression():
    report = bind(batch_results.fixed_results, edition=edition, campaign=campaign, fixed=fixed)()
    assert report['outcomes'] == {'loss': 704} and not report['issues']
    return report

if __name__ == '__main__':
    for check in sys.argv[1:] or ('development', 'regression'):
        verified = {'development': development, 'regression': regression}[check]()
        print(check, verified['signature'], len(verified['issues']), flush=True)
