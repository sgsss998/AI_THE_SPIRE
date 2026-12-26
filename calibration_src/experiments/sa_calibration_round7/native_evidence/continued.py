"""Extend historical 704-game limits under exactly the recorded signed physical action space."""
from argparse import ArgumentParser
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from .. import extend_caps,old_routes
from ..seven_runner import regression

def run(edition):
    bind(extend_caps.run,replay=regression.replay)(edition)
    old_routes.run(edition)

if __name__=="__main__":
    p=ArgumentParser(description=__doc__);p.add_argument("edition");run(p.parse_args().edition)
