from pathlib import Path
from ..registered_joint_boundaries.campaign import files,process,receipt
from ..calibrated_worker import build
from . import geometry

HERE = Path(__file__).resolve().parent
DEFAULT = __package__ + '.edition'
_run = build(geometry)

def worker(job,name,cap):
    if name != DEFAULT:
        raise ValueError(f'Unregistered edition: {name}')
    return _run(job,name,cap)
