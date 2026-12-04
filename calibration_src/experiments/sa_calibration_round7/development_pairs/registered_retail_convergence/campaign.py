"""Audit registered seeds on the combined game rules and state layout."""
from pathlib import Path
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_timer_runtime import campaign as prior
from . import geometry

HERE = Path(__file__).resolve().parent
DEFAULT = __package__ + '.edition'
files, receipt, process = prior.files, prior.receipt, prior.process
base = prior.base
note = bind(base.runner.old_receipts.note, geometry=geometry)
instrument = bind(base.runner.original_receipts.instrument, note=note, geometry=geometry)
tracked = bind(base.tracking.checked_plays, geometry=geometry, runner=SimpleNamespace(instrument=instrument))
trial = bind(base.runner.original.trial, checked_plays=tracked)
transcript = bind(base.runner.original.transcript, trial=trial)
audited = bind(base.tracking.worker, geometry=geometry, trial=trial, transcript=transcript, compare=prior.native_compare)
run_job = bind(base.worker, audited_worker=audited)

def worker(job, name, cap):
    return run_job(job, name, cap)
