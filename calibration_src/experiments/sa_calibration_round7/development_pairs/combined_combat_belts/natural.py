from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..combined_combat import natural as prior
from . import campaign,edition
run=bind(prior.run,campaign=campaign,edition=edition)
if __name__=='__main__':run()
