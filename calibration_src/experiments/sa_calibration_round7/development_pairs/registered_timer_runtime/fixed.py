"""Recheck all fixed registered jobs and their action-budget continuations at 3657/224."""
from importlib import import_module
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ...deep_state.historical_routes.current.build_paths.late_branches.nightmare_state.wide import fixed as prior
from ..combined_combat import fixed as cli
from . import campaign,geometry

once=bind(prior.old.legacy.once,geometry=geometry)
perform=bind(prior.old.legacy.play,once=once)
def fixed_play(task):
    with geometry.for_runtime(import_module(task[0])):return perform(task)
def main(name,workers):
    return bind(prior.before.main,geometry=geometry,batch=campaign,runner=SimpleNamespace(fixed_play=fixed_play),__file__=__file__)(name,workers)
module=SimpleNamespace(main=main,__file__=__file__)
verify=bind(prior.old.verify,geometry=geometry,batch=campaign,actual=module)
resume=bind(prior.old.resume,actual=module)
require_clean=prior.require_clean
def play(task):
    with geometry.for_runtime(import_module(task[0])):
        runner=SimpleNamespace(once=once,old=prior.old.legacy.old,episode=prior.old.legacy.episode,original=prior.old.legacy.original)
        return bind(prior.old.caps.play,fixed704=runner)(task)
continue_caps=bind(prior.old.continue_caps,verify=verify,play=play)
if __name__=='__main__':
    bind(cli.cli_main,campaign=campaign,main=main,verify=verify,resume=resume,continue_caps=continue_caps)()
