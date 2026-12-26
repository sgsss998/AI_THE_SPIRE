"""Independently verify both cohorts, including their signed registrations and natural endings."""
from argparse import ArgumentParser
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..unified_physical_calibration import batch_results as checks
from ..registered_bell_hand_and_rewards import cohorts
from . import coordinator,edition,fixed

def verify(mode):
    if mode=='development':
        result=bind(checks.development,edition=edition,campaign=coordinator,cohorts=cohorts,
                    DEV_NAME='development-converged-heart-and-rewards-200-v2')()
        assert result['repeated']==200 and result['results']['outcomes']=={'loss':200} and not result['issues']
    else:
        result=bind(checks.fixed_results,edition=edition,campaign=coordinator,fixed=fixed)()
        assert result['outcomes']=={'loss':704} and not result['issues']
    print(mode,result['signature'],len(result['issues']),flush=True)

if __name__=='__main__':
    p=ArgumentParser();p.add_argument('mode',choices=('development','fixed'));verify(p.parse_args().mode)
