"""Measure exactly the recorded number of original monsters at the final discarding decision."""
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic,sleep
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_corpse_retain import original as pending
from ..registered_split_discard import original as previous
from . import source
def run(i,discard=False):
    source_file=previous.old.source.HERE/'peer.py';script=source_file.read_text()
    _,r=source.record(i);expected=len(r['after']['rows']['physical_order'])
    assert script.count('len(actors)!=5')==1 and expected in (3,7)
    with TemporaryDirectory() as td:
        root=Path(td);(root/'peer.py').write_text(script.replace('len(actors)!=5',f'len(actors)!={expected}'))
        legacy=SimpleNamespace(**dict(vars(previous.old.source),HERE=root))
        shared=SimpleNamespace(**dict(vars(previous.old),source=legacy))
        return bind(previous.run,source=source,old=shared)(i,discard_bottle=discard)
if __name__=='__main__':
    cutoff=monotonic()+2400
    while not (pending.HERE/'ORIGINAL_1826_present.json').exists():
        if monotonic()>cutoff:raise TimeoutError('Earlier original run has not finished')
        sleep(4)
    for i in (4704,6545):run(i)
