"""Version-bound development batches and original transcript jobs with physical command verification."""
from pathlib import Path
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ...deep_state.historical_routes.current.build_paths.late_branches.nightmare_state.wide import campaign as original
from . import native_compare
DEFAULT=__package__+'.edition'
HERE=Path(__file__).resolve().parent
files=original.files
campaign=files
receipt=original.receipt
process=original.process
geometry=original.geometry
tracked=bind(original.audited_worker,compare=native_compare)
worker=bind(original.worker,audited_worker=tracked)
COMPONENTS=('angry_deaths/actions.cpp','angry_deaths/session.py','angry_deaths/candidate.py',
 'angry_discard/session.py','angry_discard/candidate.py','escape_serpent_fruit/session.py','escape_serpent_fruit/candidate.py',
 'gremlin_live_targets/candidate.py','gremlin_live_targets/session.py','gremlin_live_targets/coordinates.py',
 'gremlin_live_targets/wide/restore.py','gremlin_live_targets/wide/controls.py','gremlin_live_targets/wide/physical.py',
 'gremlin_live_targets/wide/compare.py','gremlin_second_summon/candidate.py','gremlin_second_summon/session.py','gremlin_second_summon/audit.py',
 'gremlin_live_targets/wide/inner.py','gremlin_live_targets/wide/smoke.py','gremlin_live_targets/wide/seven.py',
 'gremlin_live_targets/wide/ORIGINAL_RIGHTS.json','gremlin_second_summon/BRANCHES.json',
 'escape_serpent_fruit/FILES.json','gremlin_live_targets/wide/PUBLIC_FILES.json','angry_deaths/FILES.json','angry_discard/FILES.json')
def environment(name):
    if name!=DEFAULT:raise ValueError('Requested edition differs from the combined registered model')
    report=original.environment(name)
    p=HERE.parent
    for f in [*(HERE/n for n in ('edition.py','core_entry.py','process_entry.py','map_entry.py','panache_entry.py',
            'native_compare.py','campaign.py','fixed.py','acceptance.py','suite.py','trainer.py','gym_env.py','evidence.py')),
              *(p/n for n in COMPONENTS)]:
        report['runner_sources'][str(f.relative_to(files.HERE))]=files.sha(f)
    report['policy_revision']+=', verify original Gremlin bodies and physical target commands'
    return report

def main():return bind(original.batch.main,DEFAULT=DEFAULT,environment=environment,runner=SimpleNamespace(worker=worker))()
if __name__=='__main__':main()
