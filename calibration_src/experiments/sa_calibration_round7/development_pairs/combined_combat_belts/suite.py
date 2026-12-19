from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..combined_combat import suite as prior
from . import acceptance,campaign,native_compare
check=bind(prior.check,native_compare=native_compare,campaign=campaign,acceptance=acceptance)
if __name__=='__main__':bind(prior.cli_main,campaign=campaign,check=check)()
