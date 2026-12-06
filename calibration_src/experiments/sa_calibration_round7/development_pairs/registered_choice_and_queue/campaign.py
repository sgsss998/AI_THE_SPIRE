"""Bind the registered seeds and all original-backed case packages to the combined environment."""
from pathlib import Path
from ..calibrated_worker import build
from ..registered_discovery_repairs import campaign as previous
from . import edition,geometry

HERE = Path(__file__).resolve().parent
DEFAULT = __package__+'.edition'
files,process,receipt = previous.files,previous.process,previous.receipt
worker = build(geometry)

def environment(name):
    if name!=DEFAULT:
        raise ValueError('Unexpected combined edition')
    with geometry.for_runtime(edition):
        shape=geometry.describe(edition.interface_signature())
    if (shape.width,shape.actions)!=(3657,224):
        raise ValueError('State or action geometry changed')
    report=previous.environment(previous.DEFAULT)
    for key,digest in files.read(HERE/'INPUTS.json').items():
        if files.sha(files.HERE/key)!=digest:
            raise ValueError('Combined environment has changed: '+key)
        report['runner_sources'][key]=digest
    report.update(entry=name,interface=edition.interface_signature().metadata())
    report['policy_revision']+=', shrine, Choke, Gremlin Horn, Setup, Unload and held potions'
    return report
