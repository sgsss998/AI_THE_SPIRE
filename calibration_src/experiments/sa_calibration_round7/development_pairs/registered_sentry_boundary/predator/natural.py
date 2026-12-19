"""Continue job #2076 on the edition containing both original Sentry repairs."""
from types import SimpleNamespace
from pathlib import Path
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from .. import natural,source
from . import campaign,edition

HERE=Path(__file__).resolve().parent
run = bind(natural.run, campaign=campaign,edition=edition,
           source=SimpleNamespace(inputs=source.inputs,campaign=source.campaign,HERE=HERE))

if __name__=='__main__':
    run()
