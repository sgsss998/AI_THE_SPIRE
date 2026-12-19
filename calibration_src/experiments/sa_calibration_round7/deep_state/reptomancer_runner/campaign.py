from types import SimpleNamespace
from pathlib import Path
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ...seven_runner import campaign as parent
from ...native_evidence import campaign as evidence
from . import geometry,episode,native_compare,receipts

checks=bind(parent.checks,episode=episode)
planner=bind(parent.planner,episode=episode.proxy)
planned=bind(parent.planned,planner=planner)
play=bind(parent.play,planner_receipt=SimpleNamespace(replay=planned),campaign_choices=SimpleNamespace(play=episode.run))
trial=bind(parent.trial,_run=receipts.instrument(play),edition_checks=checks)
transcript_trial=bind(parent.transcript_trial,episode=episode,checks=checks,receipts=receipts)
native_actions=bind(evidence.native_actions,compare=native_compare)
job=bind(parent.base.worker,normal_trial=trial,transcript_trial=transcript_trial,transcript_actions=native_actions)
_worker=bind(parent.worker,run_job=job,episode=episode,geometry=geometry)
def worker(job,edition,cap):return _worker(job,edition,cap)
assignments=parent.assignments

def environment(name):
    old=bind(parent.environment,episode=episode)
    parent_config=SimpleNamespace(environment=old,original=parent.original)
    result=bind(evidence.environment,previous=parent_config)(name)
    root=Path(__file__).resolve().parent
    for file in sorted(root.glob('*.py')):
        key='deep_state/reptomancer_runner/'+file.name
        result['runner_sources'][key]=parent.original.sha(file)
    result['policy_revision']+=', signed original dagger coordinates and survival scores'
    return result

def main():return bind(parent.main,worker=worker,environment=environment)()
if __name__=='__main__':main()
