"""Signed successor to the mixed campaign with predeclared policies for blocked shop clicks."""
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from . import campaign as earlier,shop_policy

play=bind(earlier.play,planner_receipt=SimpleNamespace(replay=shop_policy.late_replay))
trial=bind(earlier.trial,_run=earlier.original.receipts.instrument(play))
job=bind(earlier.job,normal_trial=trial)
dispatch=bind(earlier.dispatch,run_job=job)
def worker(work,edition,cap):return dispatch(work,edition,cap)
assignments=earlier.assignments

def environment(edition):
    result=earlier.environment(edition)
    root=earlier.base.parent.original.HERE
    for file in ('development_pairs/shop_policy.py','development_pairs/shop_campaign.py'):
        result['runner_sources'][file]=earlier.base.parent.original.sha(root/file)
    result['policy_revision']+=', avoid prohibited Sozu purchases without hiding the original click'
    return result
if __name__=='__main__':
    bind(earlier.base.parent.main,worker=worker,environment=environment)()
