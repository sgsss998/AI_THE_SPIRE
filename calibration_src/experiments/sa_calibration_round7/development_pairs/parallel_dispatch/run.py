"""Register the concrete worker entry and run the same signed combined edition in subprocesses."""
from pathlib import Path
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..combined_combat_belts import campaign
from .worker import worker

def environment(name):
    registration=campaign.environment(name)
    for path in (Path(__file__),Path(__file__).with_name('worker.py')):
        receipt=path.resolve()
        registration['runner_sources'][str(receipt.relative_to(campaign.files.HERE))]=campaign.files.sha(receipt)
    return registration

def main():
    return bind(campaign.prior.original.batch.main,DEFAULT=campaign.DEFAULT,environment=environment,
                runner=SimpleNamespace(worker=worker))()

if __name__=='__main__':main()
