"""Replay unchanged retail counterexamples under the signed process-aware observation geometry."""
from argparse import ArgumentParser
from pathlib import Path
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..oracles import current
from ..late_shops.courier.training import geometry


if __name__=='__main__':
    cli=ArgumentParser()
    cli.add_argument('edition')
    cli.add_argument('output',type=Path)
    args=cli.parse_args()
    bind(current.run,geometry=geometry)(args.edition,args.output)
