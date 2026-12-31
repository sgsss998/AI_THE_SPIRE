"""Repeat retained card, discard, reward and naturally played original games on one edition."""
from pathlib import Path
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ... import campaign,returned_shop_and_jaw_thorns as edition
from ..v79 import controls,retained
from ..v77 import retained as replay
HERE=Path(__file__).resolve().parent

def one(job):
    return bind(replay.one,edition=edition,HERE=HERE)(job)

def run():
    bind(retained.run,edition=edition,HERE=HERE,one=one)()

if __name__=='__main__':
    import sys
    if sys.argv[1:]==['retained']:
        run()
    else:
        for n in sys.argv[1:]:bind(controls.run,edition=edition,HERE=HERE)(int(n))
