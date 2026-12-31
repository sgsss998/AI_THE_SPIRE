from pathlib import Path
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_combat_and_merchant_gifts import edition
from ..registered_343_reward_origins import capture as cases
from ..registered_repeat_black_star import source as previous
HERE=Path(__file__).resolve().parent
files=previous.files
capture=bind(previous.capture,HERE=HERE,edition=edition,collect=SimpleNamespace(HERE=cases.HERE,bell=previous.collect.bell))
if __name__=='__main__':capture(4925)
