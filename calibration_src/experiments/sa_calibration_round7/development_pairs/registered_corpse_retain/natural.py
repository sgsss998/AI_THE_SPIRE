from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_retired_turns import cohort
from ..registered_split_discard import natural as previous
from . import original,candidate
source=SimpleNamespace(record=cohort.record,HERE=original.HERE,roster=cohort.original.capture)
run=bind(previous.run,candidate=candidate,source=source)
if __name__=='__main__':run(1826)
