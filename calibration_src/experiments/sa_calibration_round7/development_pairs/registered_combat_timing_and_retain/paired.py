"""Run the official-game journal through the combined version and the physical control bindings."""
from pathlib import Path
import sys
from ..registered_round23_liquid import compare
from ..registered_wheel_damage_timing.controls import wrap as wheel
from ..registered_forethought_reselection.controls import wrap as forethought
from ..registered_round22_fungus.timeline import wrap as elapsed
from ..registered_round22_offer.controls import wrap as bottle
from . import edition,powers

HERE=Path(__file__).resolve().parent
def run(number):
    compare.suite(edition,HERE,(wheel,forethought,bottle,elapsed,powers.wrap)).run(number)
if __name__=='__main__':
    for number in map(int,sys.argv[1:]):run(number)
