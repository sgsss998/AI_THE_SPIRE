from types import SimpleNamespace
from pathlib import Path
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_corpse_hand_selection import natural as helper
from ..registered_turn_casualties import natural as old
from . import candidate
from .real import HERE
def run(i):
    geom=candidate.geometry;geom.tail=candidate.base.geometry.tail
    worker=helper.baseline.parent.receipts.build(geom)
    return bind(helper.run,candidate=candidate,capture=SimpleNamespace(HERE=HERE,survey=old.fields.survey),
                paired=SimpleNamespace(inputs=old.inputs),geometry=geom,worker=worker)(i)
if __name__=='__main__':run(939)
