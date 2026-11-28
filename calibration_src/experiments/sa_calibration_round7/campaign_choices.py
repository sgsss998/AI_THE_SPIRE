"""Run the existing resumable development cohort with a survival policy that finishes staged choices."""
from argparse import ArgumentParser
from importlib import import_module
import resource
from time import monotonic
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from . import campaign, episode
from .deep_state.natural.loop_guard import selection_action


def select(frame,legal,rng,strategy,visits):
    if strategy=="survival":
        v=frame.state.vector
        if frame.page in ("R7_COMBAT_SINGLE_HAND","SETUP_HAND","GRID_CONFIRM") and 172 in legal and v[28]==1:
            return 172
        chosen=selection_action(frame,legal)
        if chosen is not None:
            return chosen
    return episode.select(frame,legal,rng,strategy,visits)


play=_local_dependencies(episode._run,select=select)
trial=_local_dependencies(episode.trial,_run=play)


def worker(job,edition,cap):
    started=monotonic()
    row=trial(job["seed"],job["strategy"],cap=cap,runtime=import_module(edition),verify_repeat=True)
    assert (row["seed"],row["strategy"])==(job["seed"],job["strategy"])
    row["worker_seconds"]=round(monotonic()-started,4)
    row["worker_maxrss_bytes"]=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return job["index"],campaign.encode(row)


def environment(edition):
    settings=campaign.environment(edition)
    settings["policy_revision"]="fixed-v1, survival-confirm-v3, explore-v1"
    for file in ("campaign_choices.py","deep_state/natural/loop_guard.py"):
        settings["runner_sources"][file]=campaign.sha(campaign.HERE/file)
    return settings


execute=_local_dependencies(campaign.execute,worker=worker,environment=environment)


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
        parser.error("Expected two distinct cohort names and positive limits")
    args.purpose="development-replay"
    execute(args)
