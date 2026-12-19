"""Require the Heart replay and fixed-batch results to pass their existing independent checks."""
import argparse
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_unified_candidate import verify as heart
from ..unified_physical_calibration.batch_results import fixed_results
from . import campaign, edition, gym_env, fixed704

def run(which):
    if which == 'heart':
        return bind(heart.run, edition=edition, gym_env=gym_env, HERE=campaign.HERE)()
    return bind(fixed_results, edition=edition, campaign=campaign, fixed=fixed704)()

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('check', choices=('heart','fixed'))
    run(parser.parse_args().check)
