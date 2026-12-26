from ..calibrated_worker import build
from ..registered_family_candidate.campaign import files,process,receipt
from . import geometry
DEFAULT=__package__+'.candidate'
_run=build(geometry)
def worker(job,name,cap):
    if name!=DEFAULT:raise ValueError('Unregistered event transform edition')
    return _run(job,name,cap)
