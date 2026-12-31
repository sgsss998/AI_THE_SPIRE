from ..registered_round23_corpse_clock import compare as reference
from . import edition
def run(i):return reference.previous.suite(edition,edition.HERE,(reference.wheel.wrap,edition.controls)).run(i)
if __name__=='__main__':
    import sys
    for i in map(int,sys.argv[1:] or (27,23)):run(i)
