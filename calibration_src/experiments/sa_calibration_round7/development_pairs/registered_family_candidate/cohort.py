"""Keep original cohort discovery, scoring and receipt checks shared with the preceding run."""
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_joint_boundaries import cohort as previous
from . import campaign,edition,geometry

_replay = bind(previous.batch.replay, campaign=campaign, edition=edition)

def replay(task):
    return _replay(task)

if __name__ == '__main__':
    bind(previous.main, __file__=__file__, campaign=campaign, edition=edition, geometry=geometry,
         policy_geometry=previous, replay=replay)()
