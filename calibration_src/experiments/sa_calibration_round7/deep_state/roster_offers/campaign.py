from pathlib import Path
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..reptomancer_runner import campaign as base
from ...native_evidence import campaign as evidence
from . import receipts,compare

trial=bind(base.trial,_run=receipts.instrument(base.play))
transcript_trial=bind(base.transcript_trial,receipts=receipts)
native_actions=bind(evidence.native_actions,compare=compare)
job=bind(base.parent.base.worker,normal_trial=trial,transcript_trial=transcript_trial,transcript_actions=native_actions)
dispatch=bind(base._worker,run_job=job)
def worker(work,edition,cap):return dispatch(work,edition,cap)
assignments=base.assignments

def environment(name):
    result=base.environment(name)
    root=base.parent.original.HERE
    paths=list((root/'deep_state/roster_offers').glob('*.py'))
    paths += [root/f'original_offers/{file}' for file in ('resolved.py','paired.py','compare.py','wraith.py','WRAITH.json')]
    paths.append(root/'late_shops/duplicate_potions/adapter.py')
    for p in paths:result['runner_sources'][str(p.relative_to(root))]=base.parent.original.sha(p)
    result['policy_revision']+=', original shop occurrence, nested rewards and negative Wraith Form'
    return result
def main():return bind(base.parent.main,worker=worker,environment=environment)()
if __name__=='__main__':main()
