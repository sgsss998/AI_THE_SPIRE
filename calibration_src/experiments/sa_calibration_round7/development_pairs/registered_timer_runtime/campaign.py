"""Use the existing deterministic policy runner with five appended Exploder fields."""
from importlib import import_module
from types import SimpleNamespace
from pathlib import Path
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ...deep_state.historical_routes.current.build_paths.late_branches.nightmare_state.wide import campaign as base
from ..combined_hand_and_sear import native_compare
from ..registered_bell_hand_and_rewards import campaign as signed_parent,cohorts
from . import geometry

HERE=Path(__file__).resolve().parent
DEFAULT=__package__.rsplit('.',1)[0]+'.registered_exploder_timer.edition'
files=base.files
receipt, process=base.receipt,base.process
note=bind(base.runner.old_receipts.note,geometry=geometry)
instrument=bind(base.runner.original_receipts.instrument,note=note,geometry=geometry)
tracked=bind(base.tracking.checked_plays,geometry=geometry,runner=SimpleNamespace(instrument=instrument))
trial=bind(base.runner.original.trial,checked_plays=tracked)
transcript=bind(base.runner.original.transcript,trial=trial)
audited=bind(base.tracking.worker,geometry=geometry,trial=trial,transcript=transcript,compare=native_compare)
run_job=bind(base.worker,audited_worker=audited)
def worker(job,name,cap):
    return run_job(job,name,cap)

def environment(name):
    module=import_module(name)
    if name!=DEFAULT:raise ValueError('Unexpected registered timer edition')
    with geometry.for_runtime(module):
        shape=geometry.describe(module.interface_signature())
    if (shape.width,shape.actions)!=(3657,224):raise ValueError('Incorrect timer dimensions')
    report=signed_parent.environment(signed_parent.DEFAULT)
    report.update(entry=name,interface=module.interface_signature().metadata())
    report['policy_revision']+=', original Exploder and two-hit Darkling observations'
    for path in [HERE/'campaign.py',HERE/'geometry.py',HERE/'fixed.py',HERE/'gym_env.py',
            HERE.parent/'registered_exploder_timer/FILES.json',HERE.parent/'natural_act_four/darkling_intent/FILES.json']:
        report['runner_sources'][str(path.relative_to(files.HERE))]=files.sha(path)
    return report

main=bind(signed_parent.main,DEFAULT=DEFAULT,HERE=HERE,cohorts=cohorts,environment=environment,worker=worker)
if __name__=='__main__':main()
