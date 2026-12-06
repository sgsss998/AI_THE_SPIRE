"""Run S3168 development cohorts with the original per-step checks plus the two orb-card slots."""
from argparse import ArgumentParser
from functools import lru_cache
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from . import campaign, campaign_choices, episode
from .oracles import stasis


@lru_cache(maxsize=16)
def edition_checks(runtime):
    if runtime.interface_signature().observation_dimension==3168:
        return stasis
    return episode.edition_checks(runtime)


trial=_local_dependencies(campaign_choices.trial,edition_checks=edition_checks)
run_worker=_local_dependencies(campaign_choices.worker,trial=trial)


def worker(job,edition,cap):
    return run_worker(job,edition,cap)


def environment(edition):
    env=campaign_choices.environment(edition)
    for name in ("campaign_stasis.py","oracles/extended.py","oracles/physical.py","oracles/stasis.py"):
        env["runner_sources"][name]=campaign.sha(campaign.HERE/name)
    return env


execute=_local_dependencies(campaign.execute,environment=environment,worker=worker)


if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("name")
    parser.add_argument("--edition",required=True)
    parser.add_argument("--count",type=int,required=True)
    parser.add_argument("--workers",type=int,default=4,choices=range(1,17))
    parser.add_argument("--replay-cohort",default="discovery-r6")
    parser.add_argument("--cap",type=int,default=2000)
    args=parser.parse_args()
    if not all(n.replace("-","").isalnum() for n in (args.name,args.replay_cohort)) or args.name==args.replay_cohort or min(args.count,args.cap)<1:
        parser.error("Expected two distinct development cohort names and positive limits")
    args.purpose="development-replay"
    execute(args)
