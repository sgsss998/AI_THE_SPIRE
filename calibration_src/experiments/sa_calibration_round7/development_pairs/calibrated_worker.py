"""Build the unchanged registered policy worker with an edition-specific signed observation layout."""
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from .registered_timer_runtime import campaign as previous

def build(geometry):
    base=previous.base
    note=bind(base.runner.old_receipts.note,geometry=geometry)
    instrument=bind(base.runner.original_receipts.instrument,note=note,geometry=geometry)
    tracked=bind(base.tracking.checked_plays,geometry=geometry,runner=SimpleNamespace(instrument=instrument))
    trial=bind(base.runner.original.trial,checked_plays=tracked)
    transcript=bind(base.runner.original.transcript,trial=trial)
    audited=bind(base.tracking.worker,geometry=geometry,trial=trial,transcript=transcript,compare=previous.native_compare)
    return bind(base.worker,audited_worker=audited)
