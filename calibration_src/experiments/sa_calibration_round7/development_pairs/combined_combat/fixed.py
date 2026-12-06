"""Run and audit the standard 704 registrations with the combined sources."""
from argparse import ArgumentParser
from importlib import import_module
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ...deep_state.historical_routes.current.build_paths.late_branches.nightmare_state.wide import fixed as parent
from . import campaign
fixed_play=parent.fixed_play
main=bind(parent.main,campaign=campaign,__file__=__file__)
actual=SimpleNamespace(main=main,__file__=__file__)
verify=bind(parent.verify,batch=campaign,actual=actual)
resume=bind(parent.resume,actual=actual)
continue_caps=bind(parent.continue_caps,verify=verify)
require_clean=parent.require_clean
def cli_main():
    a=ArgumentParser();a.add_argument('mode',choices=('run','resume','verify','continue'));a.add_argument('--workers',type=int,default=1);v=a.parse_args()
    if not 1<=v.workers<=16:a.error('Expected 1–16 workers')
    name=campaign.DEFAULT
    if v.mode=='verify':print(verify(campaign.files.HERE.parents[1],name,import_module(name).interface_signature().metadata()))
    else:{'run':main,'resume':resume,'continue':continue_caps}[v.mode](name,v.workers)

if __name__=="__main__":cli_main()
