"""Use the exact three historical strategy assignments with the queued-card audit."""
from argparse import ArgumentParser
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from . import campaign
from .acceptance import queue_runner

execute=_local_dependencies(campaign.execute,environment=queue_runner.environment,worker=queue_runner.worker)
if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("name");cli.add_argument("--edition",required=True)
    cli.add_argument("--count",required=True,type=int);cli.add_argument("--workers",default=3,type=int,choices=range(1,17))
    cli.add_argument("--cap",default=2000,type=int);cli.add_argument("--replay-cohort",default="discovery-r6")
    a=cli.parse_args()
    if a.name==a.replay_cohort or min(a.cap,a.count)<1 or not all(n.replace("-","").isalnum() for n in (a.name,a.replay_cohort)):
        cli.error("Expected distinct, named development cohorts and positive run size")
    a.purpose="development-replay"
    execute(a)
