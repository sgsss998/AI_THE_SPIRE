"""Restore the registered elite at its original seed, including map, pools and streams."""
from pathlib import Path
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_elite_generation import source as elite
HERE=Path(__file__).resolve().parent
files=elite.files
CASES=(6170,)
capture=bind(elite.capture,HERE=HERE)
if __name__=="__main__":
    capture(6170)
