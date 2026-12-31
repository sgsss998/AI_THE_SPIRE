from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..combined_combat import fixed as prior
from . import campaign
fixed_play=prior.fixed_play
main=bind(prior.main,campaign=campaign,__file__=__file__)
actual=SimpleNamespace(main=main,__file__=__file__)
verify=bind(prior.verify,batch=campaign,actual=actual)
resume=bind(prior.resume,actual=actual)
require_clean=prior.require_clean
continue_caps=bind(prior.continue_caps,verify=verify)
if __name__=='__main__':bind(prior.cli_main,campaign=campaign,main=main,verify=verify,resume=resume,continue_caps=continue_caps)()
