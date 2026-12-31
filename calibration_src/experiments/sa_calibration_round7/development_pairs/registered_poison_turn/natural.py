from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_turn_casualties import natural as turn
from . import original,candidate
def run():
    f=SimpleNamespace(HERE=original.HERE,survey=turn.fields.survey)
    worker=turn.original.parent.baseline.parent.receipts.build(candidate.geometry)
    bind(turn.original.parent.run,candidate=candidate,capture=f,paired=SimpleNamespace(inputs=turn.inputs),geometry=candidate.geometry,worker=worker)(8112)
if __name__=='__main__':run()
