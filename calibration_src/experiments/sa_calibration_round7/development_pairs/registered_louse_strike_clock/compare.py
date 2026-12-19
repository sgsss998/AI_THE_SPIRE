from ..registered_round23_corpse_clock import compare as reference
from . import edition
def run(number):
    return reference.previous.suite(edition,edition.HERE,(reference.wheel.wrap,edition.controls)).run(number)
if __name__=='__main__':
    import sys
    for n in map(int,sys.argv[1:] or (23,27)):run(n)
