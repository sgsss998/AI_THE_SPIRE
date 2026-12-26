"""Run the same 704 fixed registrations and resume every capped route."""
from pathlib import Path
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_unified_candidate import fixed704 as prior
from . import campaign, edition, geometry

files, DEFAULT = campaign.files, campaign.DEFAULT
_base_environment = bind(prior.environment, DEFAULT=DEFAULT, campaign=campaign, edition=edition,
                         geometry=geometry, __file__=__file__)

def environment(name):
    info = _base_environment(name)
    for src in (prior.__file__, edition.__file__):
        path = Path(src)
        info['runner_sources'][str(path.relative_to(files.HERE))] = files.sha(path)
    return info

batch = SimpleNamespace(environment=environment, DEFAULT=DEFAULT, files=files)
once = bind(prior.legacy.old.legacy.once, geometry=geometry)
perform = bind(prior.legacy.old.legacy.play, once=once)
_fixed_play = bind(prior.fixed_play, geometry=geometry, perform=perform)
_play = bind(prior.play, geometry=geometry, once=once)

def fixed_play(task):
    return _fixed_play(task)

def play(task):
    return _play(task)

def main(name, workers):
    return bind(prior.legacy.before.main, geometry=geometry, batch=batch,
                runner=SimpleNamespace(fixed_play=fixed_play), __file__=__file__)(name, workers)

actual = SimpleNamespace(main=main, __file__=__file__)
verify = bind(prior.legacy.old.verify, geometry=geometry, batch=batch, actual=actual)
resume = bind(prior.legacy.old.resume, actual=actual)
continue_caps = bind(prior.legacy.old.continue_caps, verify=verify, play=play)

if __name__ == '__main__':
    bind(prior.timer_fixed.cli.cli_main, campaign=batch, main=main, verify=verify,
         resume=resume, continue_caps=continue_caps)()
