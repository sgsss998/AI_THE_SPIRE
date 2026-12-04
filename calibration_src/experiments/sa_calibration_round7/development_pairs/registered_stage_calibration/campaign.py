"""Bind the original registered assignments to the combined encounter and Act Four edition."""
from pathlib import Path
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..unified_physical_calibration import campaign as previous
from . import cohorts,worker

HERE=Path(__file__).resolve().parent
DEFAULT=__package__+'.edition'
files=campaign=previous.files
receipt,geometry,process,run_job=previous.receipt,previous.geometry,previous.process,previous.run_job

def environment(name):
    if name!=DEFAULT:raise ValueError('Unregistered calibration edition')
    report=bind(previous.environment,DEFAULT=DEFAULT)(name)
    for rel,expected in files.read(HERE/'DEPENDENCIES.json')['sha256'].items():
        path=files.HERE/rel
        if files.sha(path)!=expected:raise ValueError('Changed registered calibration source '+rel)
        report['runner_sources'][rel]=expected
    lock=HERE/'DEPENDENCIES.json'
    report['runner_sources'][str(lock.relative_to(files.HERE))]=files.sha(lock)
    report['policy_revision']+=', registered physical boss, original card and relic encounters, and late-stage combat rules'
    return report

main=bind(previous.main,DEFAULT=DEFAULT,HERE=HERE,cohorts=cohorts,environment=environment,worker=worker.worker)
if __name__=='__main__':main()
