"""Resume audited development runs or an explicitly registered frozen run."""
import argparse
from datetime import datetime, timezone
from functools import lru_cache
from importlib import import_module
from pathlib import Path
from random import Random
import resource
import time

from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from .. import campaign, campaign_stasis, episode
from ..oracles import dome
from ..deep_state.natural import public_deep
from ..background_native import adjudicate
from . import deep_policy


@lru_cache(maxsize=32)
def checks(module):
    if module.interface_signature().observation_dimension==3173:
        return dome
    return campaign_stasis.edition_checks(module)


normal_trial = _local_dependencies(deep_policy.trial,edition_checks=checks)


def transcript_actions(folder,edition,journal_hash):
    result = adjudicate.adjudicate(folder,edition,False)
    if result["journal_sha256"]!=journal_hash or not result["passing_in_measured_scope"]:
        raise ValueError("The independently recorded original did not match the frozen simulator")
    actions=[]
    for item in result["rows"]:
        if item["status"]=="executed":
            actions.append(item["public_action"])
        elif item["status"]!="presentation_ack":
            raise ValueError("Original input has no complete physical binding")
        actions.extend(a[1] for a in item.get("incidental_actions",[]))
    return result["seed"],actions


def transcript_trial(seed, actions, cap, runtime):
    def play(seed, strategy, cap, runtime, checks):
        plan=iter(actions)
        def select(frame, legal, rng, name, visits):
            action=next(plan)
            if action not in legal:
                raise ValueError("The original action is unavailable in the simulator")
            return action
        row,trace=_local_dependencies(episode._run,select=select)(seed,strategy,cap,runtime,checks)
        if row["actions"]!=actions or next(plan,None) is not None:
            raise ValueError("Original and simulated transcripts have different lengths")
        return row,trace
    trial=_local_dependencies(episode.trial,_run=play,STRATEGIES=("native_transcript",),edition_checks=checks)
    return trial(seed,"native_transcript",cap=cap,runtime=runtime,verify_repeat=True)


def worker(job,edition,cap):
    start=time.monotonic()
    module=import_module(edition)
    strategy=job["strategy"]
    if strategy=="native_transcript":
        path=(campaign.HERE.parents[1]/job["original_folder"]).resolve()
        if not path.is_relative_to(campaign.HERE.parents[1]):
            raise ValueError("Original transcript outside project")
        seed,actions=transcript_actions(path,edition,job["native_trace_sha256"])
        if seed!=job["seed"]:
            raise ValueError("Original seed and registered job disagree")
        row=transcript_trial(seed,actions,cap,module)
    else:
        row=normal_trial(job["seed"],strategy,cap=cap,runtime=module,verify_repeat=True)
    if (row["seed"],row["strategy"])!=(job["seed"],strategy):
        raise ValueError("Incorrect worker result")
    row["worker_seconds"]=round(time.monotonic()-start,4)
    row["worker_maxrss_bytes"]=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return job["index"],campaign.encode(row)


def environment(edition):
    env=campaign_stasis.environment(edition)
    files=["acceptance/deep_policy.py","acceptance/runner.py","oracles/dome.py","dome/schema.json"]
    policy=campaign.read(campaign.HERE/"deep_state/natural/POLICY_SOURCES.json")
    for name,digest in policy["files"].items():
        path="deep_state/natural/"+name
        if campaign.sha(campaign.HERE/path)!=digest:
            raise ValueError("Deep policy code differs from the registered source")
        files.append(path)
    for file in files:
        env["runner_sources"][file]=campaign.sha(campaign.HERE/file)
    env["policy_revision"]+=", natural deep planning "+policy["bundle"]
    return env


def assignments(count,native_positions=()):
    n_native=len(native_positions)
    fixed=count*4//10
    survival=count*4//10
    deep=count//20
    explore=count-fixed-survival-n_native
    if min(explore,survival-deep)<0:
        raise ValueError("Too few games for the fixed native slots")
    policies=(["fixed"]*fixed+["survival"]*(survival-deep)+["supplies"]*(deep//2)
              +["attacks"]*(deep-deep//2)+["explore"]*explore)
    Random("R7 preassigned test policies, revision 1").shuffle(policies)
    it=iter(policies)
    return ["native_transcript" if i in native_positions else next(it) for i in range(count)]


def development_manifest(folder,count,cap,env,purpose,replay):
    if purpose!="development-replay" or not replay:
        raise ValueError("Register the frozen holdout independently before running")
    original=campaign.RUNS/replay/"manifest.json"
    old=campaign.read(original)
    if old.get("purpose")=="acceptance" or count>len(old["jobs"]):
        raise ValueError("Invalid development source cohort")
    jobs=[dict(index=i,seed=job["seed"],strategy=style) for i,(job,style) in
          enumerate(zip(old["jobs"][:count],assignments(count),strict=True))]
    data=dict(created=datetime.now(timezone.utc).isoformat(),cap=cap,purpose=purpose,replay_cohort=replay,
              source_manifest_sha256=campaign.sha(original),environment=env,jobs=jobs,
              verification="Preassigned mix with independent per-seed planning, replay and field checks")
    campaign.write(folder/"manifest.json",data)
    return data


execute=_local_dependencies(campaign.execute,environment=environment,worker=worker,new_manifest=development_manifest)


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("name")
    cli.add_argument("--edition",required=True)
    cli.add_argument("--count",type=int,required=True)
    cli.add_argument("--workers",type=int,choices=range(1,17),default=4)
    cli.add_argument("--cap",type=int,default=2000)
    cli.add_argument("--replay-cohort",default="discovery-r6")
    cli.add_argument("--freeze",type=Path)
    args=cli.parse_args()
    if not args.name.replace("-","").isalnum() or not args.replay_cohort.replace("-","").isalnum() or min(args.count,args.cap)<=0:
        cli.error("Expected a valid cohort and positive sizes")
    if args.freeze:
        args.purpose="acceptance"
        args.replay_cohort=None
        path=campaign.RUNS/args.name/"manifest.json"
        if args.count!=10000 or adjudicate.validate_freeze(args.freeze,path)!=args.edition:
            raise ValueError("Official run requires exactly the registered frozen cohort")
        if campaign.read(path)["freeze_sha256"]!=campaign.sha(args.freeze):
            raise ValueError("The registered freeze changed")
    else:
        args.purpose="development-replay"
        if args.name==args.replay_cohort:
            raise ValueError("Development source and replay must differ")
    execute(args)


if __name__=="__main__":
    main()
