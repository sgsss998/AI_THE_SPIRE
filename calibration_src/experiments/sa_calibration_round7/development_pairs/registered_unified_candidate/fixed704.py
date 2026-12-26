"""Run the original registered 704 seeds with the unified Heart and three-shapes edition."""
from importlib import import_module
from pathlib import Path
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_timer_runtime import fixed as timer_fixed
from ..registered_discovery_repairs import campaign as original_campaign
from . import campaign, edition, geometry

DEFAULT, files = campaign.DEFAULT, campaign.files
def environment(name):
    if name != DEFAULT:
        raise ValueError(f'Expected {DEFAULT}, got {name}')
    report = original_campaign.environment(original_campaign.DEFAULT)
    report.update(entry=name, interface=edition.interface_signature().metadata())
    for path in (Path(__file__), Path(campaign.__file__), Path(geometry.__file__),
                 Path(__file__).parent.parent / 'calibrated_worker.py'):
        report['runner_sources'][str(path.relative_to(files.HERE))] = files.sha(path)
    return report

legacy = timer_fixed.prior
once = bind(legacy.old.legacy.once,geometry=geometry)
perform = bind(legacy.old.legacy.play,once=once)
def fixed_play(task):
    with geometry.for_runtime(import_module(task[0])):
        return perform(task)
def main(name,workers):
    return bind(legacy.before.main,geometry=geometry,batch=SimpleNamespace(environment=environment),
                runner=SimpleNamespace(fixed_play=fixed_play),__file__=__file__)(name,workers)
actual = SimpleNamespace(main=main,__file__=__file__)
batch = SimpleNamespace(environment=environment,DEFAULT=DEFAULT,files=files)
verify = bind(legacy.old.verify,geometry=geometry,batch=batch,actual=actual)
resume = bind(legacy.old.resume,actual=actual)
def play(task):
    with geometry.for_runtime(import_module(task[0])):
        runner=SimpleNamespace(once=once,old=legacy.old.legacy.old,episode=legacy.old.legacy.episode,original=legacy.old.legacy.original)
        return bind(legacy.old.caps.play,fixed704=runner)(task)
continue_caps = bind(legacy.old.continue_caps,verify=verify,play=play)
if __name__=='__main__':
    bind(timer_fixed.cli.cli_main,campaign=batch,main=main,verify=verify,resume=resume,continue_caps=continue_caps)()
