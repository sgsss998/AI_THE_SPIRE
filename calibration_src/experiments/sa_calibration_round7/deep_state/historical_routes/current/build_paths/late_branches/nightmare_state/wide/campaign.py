"""Run audited campaigns at 3652/224 with the original process manifest and physically selected session."""
from importlib import import_module
from pathlib import Path
from types import SimpleNamespace
import json
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from experiments.sa_calibration_round7 import campaign as files
from experiments.sa_calibration_round7.acceptance_wide import runtime as legacy
from experiments.sa_calibration_round7.ordinary_pairs.reward_inventory.map_return.integration import batch,runner
from experiments.sa_calibration_round7.development_pairs.v77 import campaign as tracking
from ....panache.wide import campaign as prior
from . import geometry,native_compare

DEFAULT='experiments.sa_calibration_round7.deep_state.historical_routes.current.build_paths.late_branches.nightmare_state.full'
P=Path(__file__).resolve().parent
source_files=('geometry.py','campaign.py','native_compare.py','fixed.py','acceptance.py','suite.py','gym_env.py','trainer.py',
              '../full.py','../edition.py','../schema.json','../state.cpp','../gym_env.py',
              '../pair.py','../entry.cpp','../VANILLA_40.json.gz','../VANILLA_MIXED_400.json.gz',
              '../extent.cpp','../extents.py')
clock_note=bind(runner.old_receipts.note,geometry=geometry)
instrument=bind(runner.original_receipts.instrument,note=clock_note,geometry=geometry)
tracked=bind(tracking.checked_plays,geometry=geometry,runner=SimpleNamespace(instrument=instrument))
trial=bind(runner.original.trial,checked_plays=tracked)
transcript=bind(runner.original.transcript,trial=trial)
audited_worker=bind(tracking.worker,geometry=geometry,trial=trial,transcript=transcript,compare=native_compare)
process=legacy.process
receipt=legacy.receipt
campaign=files

def worker(job,name,cap):
    ix,blob=audited_worker(job,name,cap)
    row=json.loads(blob)
    row['audited_process_sha256']=receipt(row,job)
    return ix,json.dumps(row,ensure_ascii=False,separators=(',',':'))

def environment(name):
    module=import_module(name)
    with geometry.for_runtime(module):geometry.describe(module.interface_signature())
    parent=module.card_parent
    report=prior.environment(parent.__name__)
    hashes=report['runner_sources']
    for f in [*(P/n for n in source_files),Path(module.__file__)]:
        hashes[str(f.resolve().relative_to(files.HERE.resolve()))]=files.sha(f)
    report.update(entry=name,interface=module.interface_signature().metadata(),
                  policy_revision=report['policy_revision']+', same 224 actions with physical per-card values at 3446..3651')
    return report

def main():
    return bind(batch.main,DEFAULT=DEFAULT,environment=environment,runner=SimpleNamespace(worker=worker))()
if __name__=='__main__':main()
