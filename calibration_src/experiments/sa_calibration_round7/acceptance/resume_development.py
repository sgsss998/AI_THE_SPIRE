"""Resume an existing development cohort and retain every discrepant public floor as a measured issue."""
from argparse import ArgumentParser
from importlib import import_module
from time import monotonic
import resource
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from .. import campaign,episode
from . import runner,late_runner,queue_runner,planner_receipt,register

def worker(job,edition,cap):
    module=import_module(edition)
    if job["strategy"] not in (*late_runner.LATE,*late_runner.deep_policy.public_deep.POLICIES):
        return runner.worker(job,edition,cap)
    start=monotonic()
    trial=_local_dependencies(episode.trial,_run=planner_receipt.replay,edition_checks=queue_runner.checks,
                               STRATEGIES=(*late_runner.LATE,*late_runner.deep_policy.public_deep.POLICIES))
    row=trial(job["seed"],job["strategy"],cap=cap,runtime=module,verify_repeat=True)
    row["worker_seconds"]=round(monotonic()-start,4)
    row["worker_maxrss_bytes"]=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    row["planner_audit_revision"]="independent-trace-and-kernel-floor-v1"
    return job["index"],campaign.encode(row)


def resume(name,workers,original_runner):
    folder=campaign.RUNS/name
    path=folder/"manifest.json"
    data=campaign.read(path)
    if data["purpose"]!="development-replay":
        raise ValueError("Previously observed seeds only; acceptance cannot use an amended runner")
    audited=import_module(__package__+"."+original_runner)
    if data["environment"]!=audited.environment(data["environment"]["entry"]):
        raise ValueError("Environment or original policy changed")
    files=("acceptance/planner_receipt.py","acceptance/resume_development.py","acceptance/queue_runner.py","acceptance/late_runner.py")
    amendment=dict(purpose="development-replay",original_manifest=campaign.sha(path),original_runner=original_runner,
        files={f:campaign.sha(campaign.HERE/f) for f in files},
        rule="Prior rows passed the original stricter comparison. Continue the same assignments. Require identical public actions and all public frame hashes, independently record incorrect public floor as a semantic failure.")
    record=folder/"AMENDMENT.json"
    if record.exists():
        if campaign.read(record)!=amendment:raise ValueError("Development amendment changed")
    else:register.exclusive(record,amendment)
    from types import SimpleNamespace
    args=SimpleNamespace(name=name,count=len(data["jobs"]),workers=workers,edition=data["environment"]["entry"],cap=data["cap"],
        purpose=data["purpose"],replay_cohort=data["replay_cohort"])
    _local_dependencies(campaign.execute,worker=worker,environment=audited.environment)(args)

if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("name");cli.add_argument("--workers",type=int,required=True,choices=range(1,17));cli.add_argument("--runner",choices=("runner","late_runner"),required=True)
    args=cli.parse_args()
    if not args.name.replace("-","").isalnum():cli.error("Invalid cohort name")
    resume(args.name,args.workers,args.runner)
