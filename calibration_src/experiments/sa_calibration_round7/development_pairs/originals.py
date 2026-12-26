"""Use the same frozen worker for held original transcripts as for the case-rescore tool."""
from argparse import ArgumentParser
from importlib import import_module
from pathlib import Path
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..deep_state.smith_fear import originals as parent
from . import campaign

if __name__=='__main__':
    p=ArgumentParser();p.add_argument('edition');p.add_argument('directory',type=Path);p.add_argument('case',type=int,choices=range(1,5))
    args=p.parse_args()
    bind(parent.run,edition=import_module(args.edition),campaign=campaign,HERE=args.directory)(args.case)
