"""Recover the living boss before the first split on each signed original 343 route."""
from pathlib import Path
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_child_split_lifecycle import source as old
from ..registered_remaining_deaths import capture as roster
from ..registered_looter_terminal.audit import read_packed
HERE=Path(__file__).resolve().parent
IDS=(1165,6361,9091,9822)

def record(i):
    sig=roster.edition.interface_signature().state_sha256
    p=roster.HERE/'states'/sig/f'{i:04}.json.gz'
    case=read_packed(p)
    assert case['signature']==sig and case['summary']['card']=='Dagger Throw' and not case['summary']['new']
    return p,case

def run(i):
    p,case=record(i)
    item=dict(index=i,job=case['source_job'],route=case['source_route'])
    db=SimpleNamespace(read=lambda _:dict(cases=[item]),write=roster.d.write)
    survey=SimpleNamespace(campaign=db,HERE=HERE)
    load=SimpleNamespace(recover=lambda _:case['inputs'])
    bind(old.capture_one,survey=survey,capture=load,HERE=HERE)(i,roster.edition)

if __name__=='__main__':
    for i in IDS:run(i)
