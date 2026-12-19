from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_adventurer_rewards import pair as earlier
from . import candidate
from .source import HERE
run=bind(earlier.run,candidate=candidate,HERE=HERE)
if __name__ == "__main__":
    for branch in ("registered_hand","control_without_regret","calendar_only"):
        run(3245,branch)
