"""The combined 3652 runner with both additional potion/reward bindings pinned to the process registration."""
from pathlib import Path
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..combined_combat import campaign as prior
from . import core_entry
DEFAULT=__package__+'.edition'
HERE=Path(__file__).resolve().parent
files=campaign=prior.files
process=prior.process
geometry=prior.geometry
receipt=prior.receipt
worker=prior.worker
COMPONENTS=('fixed_bowl/candidate.py','fixed_bowl/session.py','fixed_bowl/FILES.json',
            'liquid_memory_belt/effects.cpp','liquid_memory_belt/session.py','liquid_memory_belt/candidate.py','liquid_memory_belt/REGISTRATION.json',
            'liquid_memory_belt/fixed_compare.py','liquid_memory_belt/verify.py','liquid_memory_belt/fixed_original.py',
            'liquid_memory_belt/audit_original.py','fixed_bowl/source.py','fixed_bowl/verify.py','combined_combat/FILES.json')
def environment(name):
    report=bind(prior.environment,DEFAULT=DEFAULT)(name)
    for f in [*(HERE/n for n in ('edition.py','core_entry.py','process_entry.py','map_entry.py','panache_entry.py',
            'native_compare.py','campaign.py','fixed.py','acceptance.py','suite.py','trainer.py','gym_env.py','evidence.py')),
              *(HERE.parent/n for n in COMPONENTS),
              *(HERE.parent/'liquid_memory_belt'/f'fixed-{seed}-{kind}.json.gz' for seed in (4000027,4000047,5000036,8000016) for kind in ('settled','matched'))]:
        report['runner_sources'][str(f.relative_to(files.HERE))]=files.sha(f)
    report['policy_revision']+=', physical bowl inventory and queued Liquid Memories bottle action'
    return report

def main():return bind(prior.original.batch.main,DEFAULT=DEFAULT,environment=environment,runner=SimpleNamespace(worker=worker))()
if __name__=='__main__':main()
