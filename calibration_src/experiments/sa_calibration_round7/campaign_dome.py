"""Rerun the same historical assignments with the latest pending-move checks."""
from argparse import ArgumentParser
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from . import campaign
from .acceptance import runner


def environment(edition):
    config=runner.environment(edition)
    config["runner_sources"]["campaign_dome.py"]=campaign.sha(campaign.HERE/"campaign_dome.py")
    return config


execute=_local_dependencies(campaign.execute,environment=environment,worker=runner.worker)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("name");cli.add_argument("--edition",required=True)
    cli.add_argument("--count",type=int,required=True);cli.add_argument("--workers",type=int,choices=range(1,17),default=3)
    cli.add_argument("--cap",type=int,default=2000);cli.add_argument("--replay-cohort",default="discovery-r6")
    args=cli.parse_args()
    if (min(args.count,args.cap)<=0 or args.name==args.replay_cohort or
            not all(n.replace("-","").isalnum() for n in (args.name,args.replay_cohort))):
        cli.error("Expected distinct valid run names and positive limits")
    args.purpose="development-replay"
    execute(args)
