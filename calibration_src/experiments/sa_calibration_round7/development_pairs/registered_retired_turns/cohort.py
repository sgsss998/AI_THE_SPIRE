from pathlib import Path
from types import SimpleNamespace
from time import monotonic,sleep
import sys
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_split_discard import natural as previous
from ..registered_death_inventory_a39 import inventory
from . import original,on_a39

def record(i):
    sig=inventory.edition.interface_signature().state_sha256;p=inventory.HERE/'states'/sig/f'{i:04}.json.gz'
    deadline=monotonic()+1200
    while not p.is_file():
        if monotonic()>deadline:raise RuntimeError('Missing registered a39 state '+str(i))
        sleep(2)
    return p,original.read_packed(p)
source=SimpleNamespace(record=record,HERE=original.HERE/'a39_final',roster=original.capture)
run=bind(previous.run,candidate=on_a39,source=source)
if __name__=='__main__':
    for i in map(int,sys.argv[1:]):run(i)
