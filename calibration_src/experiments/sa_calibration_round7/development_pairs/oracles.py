"""Replay the historical real-game examples under signed physical Reptomancer coordinates."""
from argparse import ArgumentParser
from pathlib import Path
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..oracles import current
from ..deep_state.reptomancer_runner import geometry

run=bind(current.run,geometry=geometry)
if __name__=='__main__':
    p=ArgumentParser();p.add_argument('edition');p.add_argument('output',type=Path)
    args=p.parse_args();run(args.edition,args.output)
