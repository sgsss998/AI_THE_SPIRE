from pathlib import Path
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..combined_combat_belts import campaign as prior
from . import native_compare
from .worker import worker
DEFAULT=__package__+'.edition'
HERE=Path(__file__).resolve().parent
files=campaign=prior.files
process=prior.process
geometry=prior.geometry
receipt=prior.receipt
tracked=bind(prior.prior.tracked,compare=native_compare)
run_job=bind(prior.worker,audited_worker=tracked)
LOCAL=('edition.py','core_entry.py','process_entry.py','map_entry.py','panache_entry.py',
    'native_compare.py','campaign.py','worker.py','fixed.py','acceptance.py','suite.py','trainer.py','gym_env.py','evidence.py','ninth.py')
COMPONENTS=('combined_combat_belts/FILES.json','hexaghost_terminal/terminal.cpp','hexaghost_terminal/session.py','hexaghost_terminal/core_entry.py',
    'hexaghost_terminal/PUBLISH.json','single_hand_belt/session.py','single_hand_belt/audit.py','single_hand_belt/candidate.py','single_hand_belt/FILES.json',
    'fixed_hand_bottles/candidate.py','fixed_hand_bottles/session.py','fixed_hand_bottles/queue.cpp','fixed_hand_bottles/FILES.json',
    'hexaghost_burn/compare.py','hexaghost_burn/receipts.py','retail_bowl_binding/controls.py','retail_bowl_binding/FILES.json',
    'card_instances_fresh/outcomes.py','card_instances_fresh/repeat_outcomes.py','card_instances_fresh/living_powers.py','card_instances_fresh/OUTCOMES_9.json',
    'card_instances_fresh/LIVING_POWERS_9.json','card_instances_fresh/RETAIL_REPEAT_9.json')
def environment(name):
    if name!=DEFAULT:raise ValueError('Wrong registered joint edition')
    report=bind(prior.environment,DEFAULT=DEFAULT)(name)
    for f in [*(HERE/n for n in LOCAL),*(HERE.parent/n for n in COMPONENTS)]:
        report['runner_sources'][str(f.relative_to(files.HERE))]=files.sha(f)
    report['policy_revision']+=', registered importable workers, eleven fixed hand-potion incidents, witnessed terminal Sear/Burn/Bowl'
    return report

def main():return bind(prior.prior.original.batch.main,DEFAULT=DEFAULT,environment=environment,runner=SimpleNamespace(worker=worker))()
if __name__=='__main__':main()
