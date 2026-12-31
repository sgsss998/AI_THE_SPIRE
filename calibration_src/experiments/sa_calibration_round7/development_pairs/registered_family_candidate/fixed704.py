"""Bind the original fixed jobs, worker processes and continued routes to the family edition."""
from pathlib import Path
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_joint_boundaries import fixed704 as joint
from . import campaign,edition,geometry

prior=joint.prior
files,DEFAULT=campaign.files,campaign.DEFAULT
_base = bind(prior.environment,DEFAULT=DEFAULT,campaign=campaign,edition=edition,geometry=geometry,__file__=__file__)

def environment(name):
    report=_base(name)
    for src in (edition.__file__,joint.__file__,prior.__file__):
        path=Path(src)
        report['runner_sources'][str(path.relative_to(files.HERE))]=files.sha(path)
    return report

once=bind(prior.legacy.old.legacy.once,geometry=geometry)
perform=bind(prior.legacy.old.legacy.play,once=once)
_fixed_play=bind(prior.fixed_play,geometry=geometry,perform=perform)
_play=bind(prior.play,geometry=geometry,once=once)

def fixed_play(task):
    return _fixed_play(task)

def play(task):
    return _play(task)

batch=SimpleNamespace(environment=environment,DEFAULT=DEFAULT,files=files)

def main(name,workers):
    return bind(joint.main,geometry=geometry,batch=batch,fixed_play=fixed_play,__file__=__file__)(name,workers)

actual=SimpleNamespace(main=main,__file__=__file__)
verify=bind(prior.legacy.old.verify,geometry=geometry,batch=batch,actual=actual)
resume=bind(prior.legacy.old.resume,actual=actual)
continue_caps=bind(prior.legacy.old.continue_caps,verify=verify,play=play)

if __name__=='__main__':
    bind(prior.timer_fixed.cli.cli_main,campaign=batch,main=main,verify=verify,
         resume=resume,continue_caps=continue_caps)()
