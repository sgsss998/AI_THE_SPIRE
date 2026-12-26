"""Replay registered jobs with the integrated edition and its own geometry."""
from pathlib import Path
from ...calibrated_worker import build
from ...registered_retail_convergence.coordinator import files, process, receipt
from . import geometry

HERE = Path(__file__).resolve().parent
DEFAULT = __package__ + '.edition'
_run = build(geometry)

def worker(job, name, cap):
    if name != DEFAULT:
        raise ValueError(f'Expected {DEFAULT}, got {name}')
    return _run(job, name, cap)
