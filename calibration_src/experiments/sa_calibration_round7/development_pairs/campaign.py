"""Mixed cohorts using the frozen original comparator and a terminating single-card retain policy."""
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..deep_state.roster_offers import campaign as original
from . import retention

base=original.base
play=bind(base.play,campaign_choices=SimpleNamespace(play=retention.run))
trial=bind(base.trial,_run=original.receipts.instrument(play))
job=bind(original.job,normal_trial=trial)
dispatch=bind(original.dispatch,run_job=job)
def worker(work,edition,cap):return dispatch(work,edition,cap)
assignments=original.assignments

def environment(edition):
    result=original.environment(edition)
    root=base.parent.original.HERE
    for name in ('development_pairs/campaign.py','development_pairs/retention.py'):
        result['runner_sources'][name]=base.parent.original.sha(root/name)
    result['policy_revision']+=', confirm selected single RETAIN for survival'
    return result

if __name__=='__main__':
    bind(base.parent.main,worker=worker,environment=environment)()
