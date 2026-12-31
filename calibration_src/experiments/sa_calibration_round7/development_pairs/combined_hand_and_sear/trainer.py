from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..combined_combat_belts import trainer as prior
from . import acceptance,campaign
probe=bind(prior.probe,runtime=campaign,__package__=__package__)
train=bind(prior.train,gate=acceptance,runtime=campaign,__package__=__package__)
if __name__=='__main__':bind(prior.prior.cli_main,campaign=campaign,probe=probe,train=train)()
