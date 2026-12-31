from pathlib import Path
import sys
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_repeat_black_star import source as original
from ..registered_rooms_and_boss_gifts import edition
HERE=Path(__file__).resolve().parent
CASES=(1750,4925,9163)
files=original.files
capture=bind(original.capture,HERE=HERE)
if __name__=='__main__':
    for i in map(int,sys.argv[1:]):capture(i)
