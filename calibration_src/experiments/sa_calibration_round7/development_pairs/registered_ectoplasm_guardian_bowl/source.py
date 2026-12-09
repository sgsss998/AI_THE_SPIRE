from pathlib import Path
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_repeat_black_star import source as prior
HERE=Path(__file__).resolve().parent
files,edition=prior.files,prior.edition
capture=bind(prior.capture,HERE=HERE)
if __name__=='__main__':capture(5965)
