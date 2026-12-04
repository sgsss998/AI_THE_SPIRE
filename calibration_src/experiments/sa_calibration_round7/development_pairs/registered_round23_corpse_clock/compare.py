"""Append only the corpse clock controls to the existing full original comparator."""
from ..registered_round23_liquid import compare as previous
from ..registered_wheel_damage_timing import controls as wheel
from . import controls,edition
from .original import HERE
def run():previous.suite(edition,HERE,extra_controls=(wheel.wrap,controls.controls)).run(23)
if __name__=='__main__':run()
