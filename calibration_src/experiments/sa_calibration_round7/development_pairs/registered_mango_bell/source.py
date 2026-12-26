from pathlib import Path
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_following_bell import source as earlier
HERE=Path(__file__).resolve().parent
files,elite,edition=earlier.files,earlier.elite,earlier.edition
capture=bind(earlier.capture,HERE=HERE)
if __name__=='__main__':capture(6170)
