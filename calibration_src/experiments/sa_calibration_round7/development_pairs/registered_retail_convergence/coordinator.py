"""Pin all observer, menu and runtime sources while retaining the original job assignments."""
from pathlib import Path
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_timer_runtime import campaign as before
from ..registered_bell_hand_and_rewards import cohorts
from . import campaign as jobs, edition, geometry

HERE,DEFAULT,files,receipt,process,worker = jobs.HERE,jobs.DEFAULT,jobs.files,jobs.receipt,jobs.process,jobs.worker

def environment(name):
    if name != DEFAULT:
        raise ValueError('Unexpected convergence edition')
    with geometry.for_runtime(edition):
        shape = geometry.describe(edition.interface_signature())
    assert (shape.width,shape.actions) == (3657,224)
    report = before.environment(before.DEFAULT)
    copies = report['runner_sources']
    paths = [HERE / (s+'.py') for s in ('core_entry','process_entry','map_entry','panache_entry','edition','geometry','campaign','coordinator')]
    for package in ('registered_ectoplasm_rewards','registered_wheel_removal','registered_fruit_reward',
                    'natural_act_four/corpse_observation'):
        paths.append(HERE.parent/package/'FILES.json')
    for path in paths:
        copies[str(path.relative_to(files.HERE))]=files.sha(path)
    report.update(entry=name,interface=edition.interface_signature().metadata())
    report['policy_revision'] += ', settled enemy-turn effects and original reward alternatives'
    return report

main = bind(before.signed_parent.main, DEFAULT=DEFAULT,HERE=HERE,cohorts=cohorts,environment=environment,worker=worker)
if __name__=='__main__':main()
