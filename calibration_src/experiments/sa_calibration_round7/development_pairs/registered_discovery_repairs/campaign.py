from pathlib import Path
from ..calibrated_worker import build
from ..registered_retail_convergence import coordinator as previous
from . import geometry
HERE=Path(__file__).resolve().parent
DEFAULT=__package__+'.edition'
files,process,receipt=previous.files,previous.process,previous.receipt
run_job=build(geometry)

def worker(job,name,cap):
    return run_job(job,name,cap)

def environment(name):
    from . import edition
    if name!=DEFAULT:raise ValueError('Expected the combined discovery candidate')
    with geometry.for_runtime(edition):
        shape=geometry.describe(edition.interface_signature())
    if (shape.width,shape.actions)!=(3657,224):raise ValueError('Unexpected model input')
    result=previous.environment(previous.DEFAULT)
    result.update(entry=name,interface=edition.interface_signature().metadata())
    pins=files.read(HERE/'INPUTS.json')
    for key,digest in pins.items():
        if files.sha(files.HERE/key)!=digest:raise ValueError('Registered dependency changed: '+key)
        result['runner_sources'][key]=digest
    result['policy_revision']+=', physical upgrades and offerings, paid events, wheel and Curl Up'
    return result
