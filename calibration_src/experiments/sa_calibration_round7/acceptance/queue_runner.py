"""Run all announced policies with an independent audit of unresolved hand-potion effects."""
from functools import lru_cache
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from .. import campaign
from ..oracles import queued
from . import late_runner,runner

@lru_cache(maxsize=16)
def checks(edition):
    if edition.interface_signature().observation_dimension==3323:return queued
    return runner.checks(edition)

normal_trial=_local_dependencies(late_runner.trial,edition_checks=checks)
transcript_trial=_local_dependencies(runner.transcript_trial,checks=checks)
run_job=_local_dependencies(runner.worker,normal_trial=normal_trial,transcript_trial=transcript_trial)

def worker(job,edition,cap):
    return run_job(job,edition,cap)

def environment(edition):
    env=late_runner.environment(edition)
    for name in ("acceptance/queue_runner.py","oracles/queued.py","selection_inventory/schema.json","selection_inventory/audit.py"):
        env["runner_sources"][name]=campaign.sha(campaign.HERE/name)
    return env

assignments=late_runner.assignments
execute=_local_dependencies(campaign.execute,environment=environment,worker=worker,new_manifest=late_runner.development_manifest)
main=_local_dependencies(runner.main,execute=execute)
if __name__=="__main__":main()
