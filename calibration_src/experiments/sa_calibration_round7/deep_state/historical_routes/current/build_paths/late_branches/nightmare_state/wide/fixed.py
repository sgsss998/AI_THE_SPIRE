"""Run, resume or verify the original fixed 704 cohort using the signed 3652-field episode."""
from argparse import ArgumentParser
from importlib import import_module
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from experiments.sa_calibration_round7.ordinary_pairs.reward_inventory.map_return.integration import fixed as before
from experiments.sa_calibration_round7.acceptance_wide import fixed as old
from . import campaign,geometry

once=bind(old.legacy.once,geometry=geometry)
perform=bind(old.legacy.play,once=once)
def fixed_play(task):
    with geometry.for_runtime(import_module(task[0])):return perform(task)
def main(name,workers):
    return bind(before.main,geometry=geometry,batch=campaign,runner=SimpleNamespace(fixed_play=fixed_play),__file__=__file__)(name,workers)
module=SimpleNamespace(main=main,__file__=__file__)
verify=bind(old.verify,geometry=geometry,batch=campaign,actual=module)
resume=bind(old.resume,actual=module)
require_clean=old.require_clean
def play(task):
    with geometry.for_runtime(import_module(task[0])):
        bound=SimpleNamespace(once=once,old=old.legacy.old,episode=old.legacy.episode,original=old.legacy.original)
        return bind(old.caps.play,fixed704=bound)(task)
continue_caps=bind(old.continue_caps,verify=verify,play=play)
if __name__=='__main__':
    arg=ArgumentParser();arg.add_argument('mode',choices=('run','resume','verify','continue'))
    arg.add_argument('--edition',default=campaign.DEFAULT);arg.add_argument('--workers',type=int,default=1)
    n=arg.parse_args()
    if not 1<=n.workers<=16:arg.error('Expected 1–16 workers')
    if n.mode=='verify':print(verify(campaign.files.HERE.parents[1],n.edition,import_module(n.edition).interface_signature().metadata()))
    else:{'run':main,'resume':resume,'continue':continue_caps}[n.mode](n.edition,n.workers)
