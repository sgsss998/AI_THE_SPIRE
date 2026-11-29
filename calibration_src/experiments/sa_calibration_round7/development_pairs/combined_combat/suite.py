"""Replay a previously collected full original and check independently registered process evidence."""
from argparse import ArgumentParser
from pathlib import Path
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ...deep_state.historical_routes.current.build_paths.late_branches.nightmare_state.wide import suite as base
from . import acceptance,campaign,native_compare
check=bind(base.check,native_compare=native_compare,campaign=campaign,acceptance=acceptance)
def cli_main():
    cli=ArgumentParser();cli.add_argument('--games',nargs='+',type=int,required=True);cli.add_argument('--output',required=True,type=Path)
    cli.add_argument('--also-worker',action='store_true');opts=cli.parse_args()
    if opts.output.exists():cli.error('Use a new output')
    campaign.files.write(opts.output,dict(edition=campaign.DEFAULT,rows=[check(campaign.DEFAULT,i,opts.also_worker) for i in opts.games]))

if __name__=="__main__":cli_main()
