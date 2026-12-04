"""Capture intact Slime Boss and all following inputs leading into the late optional retention decision."""
from pathlib import Path
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_death_inventory_a39 import inventory
from ..registered_split_discard import source as original
from ..registered_retired_turns import cohort
HERE=Path(__file__).resolve().parent
IDS=(5691,)
roster=original.roster
def record(i):
    path,case=cohort.record(i)
    assert case['signature']==inventory.edition.interface_signature().state_sha256
    assert not case['summary']['new'] and case['summary']['action']==170 and case['summary']['after_choice']=='RETAIN'
    return path,case
def run(i):
    return bind(original.run,record=record,HERE=HERE,roster=SimpleNamespace(d=roster.d,edition=inventory.edition))(i)
if __name__=='__main__':
    for i in IDS:run(i)
